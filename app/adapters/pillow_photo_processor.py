import struct
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

from PIL import Image, ImageOps

from app.errors import FieldViolation, InvalidArgumentError

FORMATS = ("JPEG", "PNG", "WEBP")
SIZE = (256, 256)
# Small files can decode to gigabytes. A 48 megapixel phone photo is a JPEG, which can be
# decoded at a reduced size, so the limit on what is held in memory can be lower.
MAX_PIXELS = 50_000_000
MAX_DECODED_PIXELS = 16_000_000

ORIENTATION_TAG = 0x0112
TO_UPRIGHT = {
    2: Image.Transpose.FLIP_LEFT_RIGHT,
    3: Image.Transpose.ROTATE_180,
    4: Image.Transpose.FLIP_TOP_BOTTOM,
    5: Image.Transpose.TRANSPOSE,
    6: Image.Transpose.ROTATE_270,
    7: Image.Transpose.TRANSVERSE,
    8: Image.Transpose.ROTATE_90,
}


class PillowPhotoProcessor:
    def __init__(self) -> None:
        # One image in memory at a time, however many are uploaded at once. A lock would not do:
        # the C allocator keeps up to 64 MB for every thread that has ever decoded an image.
        self._decoder = ThreadPoolExecutor(max_workers=1, thread_name_prefix="photo")

    def to_profile_photo(self, image: bytes) -> bytes:
        return self._decoder.submit(_to_square_webp, image).result()


def _to_square_webp(image: bytes) -> bytes:
    try:
        with Image.open(BytesIO(image), formats=FORMATS) as opened:
            _check_pixels(opened, MAX_PIXELS)
            opened.draft("RGB", (SIZE[0] * 2, SIZE[1] * 2))
            _check_pixels(opened, MAX_DECODED_PIXELS)
            square = ImageOps.fit(_to_8_bit(opened), SIZE, Image.Resampling.LANCZOS)
            rotation = TO_UPRIGHT.get(_orientation(opened))
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as exc:
        raise _invalid("must be a JPEG, PNG or WebP image") from exc
    if rotation is not None:
        square = square.transpose(rotation)
    output = BytesIO()
    # Encoding only the pixels drops metadata, such as where the photo was taken.
    square.save(output, "WEBP", quality=85)
    return output.getvalue()


def _check_pixels(image: Image.Image, limit: int) -> None:
    if image.width * image.height > limit:
        raise _invalid("has too many pixels; use a smaller image")


def _to_8_bit(image: Image.Image) -> Image.Image:
    if image.mode.startswith("I"):
        # 16-bit greyscale: a plain conversion would turn everything above 255 white.
        return image.point(lambda value: value * (1 / 256)).convert("L").convert("RGB")
    return image.convert("RGBA" if image.has_transparency_data else "RGB")


def _orientation(image: Image.Image) -> int:
    """Broken metadata is no reason to refuse a photo that can be shown."""
    try:
        orientation = image.getexif().get(ORIENTATION_TAG)
    except OSError, SyntaxError, ValueError, TypeError, struct.error:
        return 1
    return orientation if isinstance(orientation, int) else 1


def _invalid(description: str) -> InvalidArgumentError:
    return InvalidArgumentError([FieldViolation("image", description)])
