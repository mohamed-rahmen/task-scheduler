from pathlib import Path
from PIL import Image

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PIXELS = 25_000_000
ALLOWED_FORMATS = {"JPEG", "PNG"}


def validate_image(
        path: Path, *, max_file_size: int | None = None,
        max_pixels: int | None = None
) -> str:
    max_file_size = MAX_FILE_SIZE if max_file_size is None else max_file_size
    max_pixels = MAX_PIXELS if max_pixels is None else max_pixels
    if path.stat().st_size > max_file_size:
        raise ValueError("Image file is too large")

    try:
        with Image.open(path) as image:

            if image.format not in ALLOWED_FORMATS:
                raise ValueError("Unsupported image format")

            width, height = image.size

            if width * height > max_pixels:
                raise ValueError("Image resolution is too large")

            image.load()

            return image.format

    except (OSError, Image.DecompressionBombError) as error:
        raise ValueError("Invalid image file") from error
