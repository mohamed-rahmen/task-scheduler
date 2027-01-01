import shutil
from pathlib import Path

from fastapi import UploadFile

from api.image_validation import (
    validate_image,
    MAX_FILE_SIZE
)

MAX_FILES = 64
MAX_TOTAL_SIZE = 100 * 1024 * 1024
CHUNK_SIZE = 1024 * 1024


def save_uploaded_images(
        files: list[UploadFile],
        input_dir: Path, *,
        max_files: int | None = None,
        max_file_size: int | None = None,
        max_total_size: int | None = None,
        max_pixels: int | None = None
) -> list[Path]:
    max_files = MAX_FILES if max_files is None else max_files
    max_file_size = MAX_FILE_SIZE if max_file_size is None else max_file_size
    max_total_size = MAX_TOTAL_SIZE if max_total_size is None else max_total_size
    if not files or len(files) > max_files:
        raise ValueError("Invalid number of images")

    input_dir.mkdir(parents=True, exist_ok=False)

    sources = []
    total_size = 0

    try:
        for index, file in enumerate(files):

            path = input_dir / (str(index) + ".upload")
            file_size = 0

            with path.open("wb") as destination:

                while chunk := file.file.read(CHUNK_SIZE):

                    file_size += len(chunk)
                    total_size += len(chunk)

                    if file_size > max_file_size:
                        raise ValueError("Image file is too large")

                    if total_size > max_total_size:
                        raise ValueError("Total upload is too large")

                    destination.write(chunk)

            image_format = validate_image(
                path, max_file_size=max_file_size, max_pixels=max_pixels
            )

            extension = ".jpg" if image_format == "JPEG" else ".png"

            final_path = path.with_suffix(extension)
            path.rename(final_path)

            sources.append(final_path)

        return sources

    except Exception:
        shutil.rmtree(input_dir, ignore_errors=True)
        raise
