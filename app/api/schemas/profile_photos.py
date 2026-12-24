import base64
import binascii

from pydantic import Field

from app.api.schemas.base import RequestModel, ResponseModel
from app.errors import FieldViolation, InvalidArgumentError

MAX_IMAGE_BYTES = 10_000_000


class ReplacePhotoRequest(RequestModel):
    image: str = Field(
        min_length=1,
        max_length=4 * ((MAX_IMAGE_BYTES + 2) // 3),
        description="A JPEG, PNG or WebP file of at most 10 MB, encoded as base64.",
        examples=["iVBORw0KGgoAAAANSUhEUg=="],
    )

    def to_bytes(self) -> bytes:
        try:
            return base64.b64decode(self.image, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise InvalidArgumentError([FieldViolation("image", "must be base64")]) from exc


class PhotoResponse(ResponseModel):
    photo: str | None = Field(
        description="A square WebP image as a data URL, or null without a photo.",
        examples=["data:image/webp;base64,UklGRg=="],
    )

    @classmethod
    def from_bytes(cls, photo: bytes | None) -> PhotoResponse:
        if photo is None:
            return cls(photo=None)
        return cls(photo=f"data:image/webp;base64,{base64.b64encode(photo).decode('ascii')}")
