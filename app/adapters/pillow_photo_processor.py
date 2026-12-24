from io import BytesIO

from PIL import Image, ImageOps

from app.errors import FieldViolation, InvalidArgumentError

FORMATS = ("JPEG", "PNG", "WEBP")
SIZE = (256, 256)
# Enough for a 48 megapixel phone. Small files can decode to far more than that.
MAX_PIXELS = 50_000_000


class PillowPhotoProcessor:
    def to_profile_photo(self, image: bytes) -> bytes:
        try:
            with Image.open(BytesIO(image), formats=FORMATS) as opened:
                if opened.width * opened.height > MAX_PIXELS:
                    raise _invalid("has too many pixels; use a smaller image")
                # Lets the JPEG decoder skip detail that the resize would drop.
                opened.draft("RGB", (SIZE[0] * 2, SIZE[1] * 2))
                upright = ImageOps.exif_transpose(opened)
                pixels = upright.convert("RGBA" if upright.has_transparency_data else "RGB")
        except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as exc:
            raise _invalid("must be a JPEG, PNG or WebP image") from exc
        output = BytesIO()
        # Encoding only the pixels drops metadata, such as where the photo was taken.
        ImageOps.fit(pixels, SIZE, Image.Resampling.LANCZOS).save(output, "WEBP", quality=85)
        return output.getvalue()


def _invalid(description: str) -> InvalidArgumentError:
    return InvalidArgumentError([FieldViolation("image", description)])
