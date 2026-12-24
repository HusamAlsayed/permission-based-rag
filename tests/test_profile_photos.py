import base64
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.adapters.pillow_photo_processor import (
    MAX_DECODED_PIXELS,
    MAX_SCANS,
    START_OF_SCAN,
    PillowPhotoProcessor,
)
from app.errors import InvalidArgumentError, UnavailableError
from tests.conftest import Headers, Login

URL = "/v1/auth/profile/photo"
EMAIL = "new.user@example.com"
ORIENTATION, CAMERA_MAKE, RESOLUTION_UNIT = 0x0112, 0x010F, 0x0128


def _accept_invitation(client: TestClient, admin: Headers) -> Headers:
    invitation = {"email": EMAIL, "full_name": "New User", "position": "team-0"}
    invited = client.post("/v1/auth/invitations", json=invitation, headers=admin).json()
    password = {"invitation_token": invited["invitation_token"], "password": "super-secret"}
    assert client.post("/v1/auth/reset-password", json=password).status_code == 200
    credentials = {"email": EMAIL, "password": "super-secret"}
    token = client.post("/v1/auth/login", json=credentials).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def user(client: TestClient, login: Login) -> Headers:
    """A signed-in user with an account, unlike those of `login`."""
    return _accept_invitation(client, login("admin"))


def _encode(image: Image.Image, file_format: str = "PNG", exif: Image.Exif | None = None) -> str:
    output = BytesIO()
    image.save(output, file_format, exif=exif or Image.Exif())
    return base64.b64encode(output.getvalue()).decode()


def _decode(photo: str) -> Image.Image:
    prefix, encoded = photo.split(",")
    assert prefix == "data:image/webp;base64"
    return Image.open(BytesIO(base64.b64decode(encoded)))


def _photo(client: TestClient, headers: Headers) -> str | None:
    response = client.get(URL, headers=headers)
    assert response.status_code == 200
    photo: str | None = response.json()["photo"]
    return photo


def test_profile_has_the_name_for_the_initials(client: TestClient, user: Headers) -> None:
    response = client.get("/v1/auth/profile", headers=user)
    assert response.status_code == 200
    assert response.json() == {"email": EMAIL, "full_name": "New User", "roles": ["team-0"]}


def test_photo_can_be_added_and_removed(client: TestClient, user: Headers) -> None:
    assert _photo(client, user) is None

    added = client.put(URL, json={"image": _encode(Image.new("RGB", (40, 30)))}, headers=user)
    assert added.status_code == 200
    assert _photo(client, user) == added.json()["photo"]

    assert client.delete(URL, headers=user).status_code == 204
    assert _photo(client, user) is None


def test_photo_survives_a_password_reset(client: TestClient, user: Headers, login: Login) -> None:
    client.put(URL, json={"image": _encode(Image.new("RGB", (9, 9)))}, headers=user)
    assert _photo(client, _accept_invitation(client, login("admin"))) is not None


@pytest.mark.parametrize("file_format", ["JPEG", "PNG", "WEBP"])
def test_photo_becomes_an_upright_square_without_metadata(
    client: TestClient, user: Headers, file_format: str
) -> None:
    # Stored sideways, as phones do: upright, this is 200 by 600 with red on top.
    image = Image.new("RGB", (600, 200), "blue")
    image.paste("red", (0, 0, 300, 200))
    exif = Image.Exif()
    exif[ORIENTATION] = 6
    exif[CAMERA_MAKE] = "a camera"

    body = {"image": _encode(image, file_format, exif)}
    photo = _decode(client.put(URL, json=body, headers=user).json()["photo"])

    assert (photo.format, photo.size) == ("WEBP", (256, 256))
    assert not photo.getexif()
    pixels = photo.convert("RGB")
    red, _, blue = pixels.split()
    assert red.getpixel((128, 20)) > blue.getpixel((128, 20))  # type: ignore[operator]
    assert blue.getpixel((128, 236)) > red.getpixel((128, 236))  # type: ignore[operator]


def test_photo_keeps_transparency(client: TestClient, user: Headers) -> None:
    body = {"image": _encode(Image.new("RGBA", (20, 20), (0, 0, 0, 0)))}
    photo = _decode(client.put(URL, json=body, headers=user).json()["photo"])
    assert photo.convert("RGBA").getchannel("A").getextrema() == (0, 0)


def test_large_jpeg_is_accepted(client: TestClient, user: Headers) -> None:
    body = {"image": _encode(Image.new("L", (8064, 6048)), "JPEG")}
    assert client.put(URL, json=body, headers=user).status_code == 200


def test_malformed_metadata_does_not_matter(client: TestClient, user: Headers) -> None:
    exif = Image.Exif()
    exif[ORIENTATION] = 6
    exif[RESOLUTION_UNIT] = 2
    jpeg = base64.b64decode(_encode(Image.new("RGB", (40, 30)), "JPEG", exif))
    # The unit claims to be text instead of a number.
    number, text = b"\x01\x28\x00\x03", b"\x01\x28\x00\x02"
    if number not in jpeg:
        number, text = b"\x28\x01\x03\x00", b"\x28\x01\x02\x00"
    assert jpeg.count(number) == 1
    body = {"image": base64.b64encode(jpeg.replace(number, text)).decode()}
    assert client.put(URL, json=body, headers=user).status_code == 200


def test_16_bit_greyscale_keeps_its_brightness(client: TestClient, user: Headers) -> None:
    body = {"image": _encode(Image.new("I;16", (20, 20), 0x8000))}
    photo = _decode(client.put(URL, json=body, headers=user).json()["photo"])
    assert 120 < photo.convert("L").getpixel((128, 128)) < 136  # type: ignore[operator]


def _truncated_png() -> str:
    noise = base64.b64decode(_encode(Image.effect_noise((64, 64), 50)))
    return base64.b64encode(noise[: len(noise) // 2]).decode()


def _jpeg_with_many_scans() -> str:
    output = BytesIO()
    Image.new("L", (64, 64)).save(output, "JPEG", progressive=True)
    jpeg, end = output.getvalue()[:-2], output.getvalue()[-2:]
    last_scan = jpeg[jpeg.rindex(START_OF_SCAN) :]
    return base64.b64encode(jpeg + last_scan * MAX_SCANS + end).decode()


def test_upload_is_refused_rather_than_queued_without_limit() -> None:
    image = base64.b64decode(_encode(Image.new("RGB", (9, 9))))
    processor = PillowPhotoProcessor(max_pending=1)
    # One after the other is fine, also after a failure.
    with pytest.raises(InvalidArgumentError):
        processor.to_profile_photo(b"not an image")
    assert processor.to_profile_photo(image)

    with pytest.raises(UnavailableError):
        PillowPhotoProcessor(max_pending=0).to_profile_photo(image)


@pytest.mark.parametrize(
    ("image", "description"),
    [
        ("not base64!", "base64"),
        ("é", "base64"),
        (base64.b64encode(b"<svg onload='alert(1)'/>").decode(), "JPEG, PNG or WebP"),
        (_encode(Image.new("RGB", (4, 4)), "GIF"), "JPEG, PNG or WebP"),
        (_truncated_png(), "JPEG, PNG or WebP"),
        (_encode(Image.new("1", (4_000, MAX_DECODED_PIXELS // 4_000 + 1))), "too many pixels"),
        (_jpeg_with_many_scans(), "too complex"),
    ],
    ids=["not-base64", "not-ascii", "svg", "gif", "truncated", "too-many-pixels", "too-many-scans"],
)
def test_unusable_image_is_rejected_and_the_photo_kept(
    client: TestClient, user: Headers, image: str, description: str
) -> None:
    client.put(URL, json={"image": _encode(Image.new("RGB", (9, 9)))}, headers=user)
    before = _photo(client, user)

    response = client.put(URL, json={"image": image}, headers=user)

    assert response.status_code == 400
    [violation] = response.json()["error"]["field_violations"]
    assert violation["field"] == "image"
    assert description in violation["description"]
    assert _photo(client, user) == before


def test_photo_needs_a_token_with_an_account(client: TestClient, login: Login) -> None:
    body = {"image": _encode(Image.new("RGB", (9, 9)))}
    assert client.get(URL).status_code == 401
    assert client.put(URL, json=body).status_code == 401
    assert client.delete(URL).status_code == 401

    without_account = login("admin")
    assert _photo(client, without_account) is None
    assert client.put(URL, json=body, headers=without_account).status_code == 404
    assert client.delete(URL, headers=without_account).status_code == 404
