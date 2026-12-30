from pathlib import Path
from PIL import Image

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PIXELS = 25_000_000
ALLOWED_FORMATS = {"JPEG", "PNG"}


def validate_image(path: Path) -> str:
    if path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("Image file is too large")

    try:
        with Image.open(path) as image:

            if image.format not in ALLOWED_FORMATS:
                raise ValueError("Unsupported image format")

            width, height = image.size

            if width * height > MAX_PIXELS:
                raise ValueError("Image resolution is too large")

            image.load()

            return image.format

    except (OSError, Image.DecompressionBombError) as error:
        raise ValueError("Invalid image file") from error
