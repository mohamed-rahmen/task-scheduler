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
        input_dir: Path
) -> list[Path]:
    if not files or len(files) > MAX_FILES:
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

                    if file_size > MAX_FILE_SIZE:
                        raise ValueError("Image file is too large")

                    if total_size > MAX_TOTAL_SIZE:
                        raise ValueError("Total upload is too large")

                    destination.write(chunk)

            image_format = validate_image(path)

            extension = ".jpg" if image_format == "JPEG" else ".png"

            final_path = path.with_suffix(extension)
            path.rename(final_path)

            sources.append(final_path)

        return sources

    except Exception:
        shutil.rmtree(input_dir, ignore_errors=True)
        raise
