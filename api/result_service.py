import os
from pathlib import Path
from tempfile import mkstemp
from zipfile import ZipFile
from pathlib import PurePosixPath
from tempfile import TemporaryDirectory

from api.storage import FileStorage, validate_storage_key


def create_result_archive(
        output_dir: Path,
        expected_count: int
) -> Path:
    files = sorted(
        path for path in output_dir.glob("*.webp")
        if path.is_file() and not path.is_symlink()
    )

    if len(files) != expected_count or not files:
        raise FileNotFoundError("Job results are incomplete")

    descriptor, filename = mkstemp(suffix=".zip")
    os.close(descriptor)

    archive_path = Path(filename)

    try:
        with ZipFile(archive_path, "w") as archive:
            for path in files:
                archive.write(path, arcname=path.name)

        return archive_path

    except Exception:
        archive_path.unlink(missing_ok=True)
        raise


def create_storage_result_archive(
        storage: FileStorage,
        output_prefix: str,
        expected_count: int
) -> Path:
    validate_storage_key(output_prefix)

    keys = [
        key
        for key in storage.list_files(output_prefix)
        if PurePosixPath(key).suffix == ".webp"
    ]

    if expected_count <= 0 or len(keys) != expected_count:
        raise FileNotFoundError("Job results not found")

    if len({key.casefold() for key in keys}) != len(keys):
        raise ValueError("Duplicate result keys")

    with TemporaryDirectory(
            prefix="taskflow-results-"
    ) as temp_dir:

        workspace = Path(temp_dir)

        for key in keys:
            validate_storage_key(key)

            path = PurePosixPath(key)

            if path.parent != PurePosixPath(output_prefix):
                raise ValueError("Invalid result key")

            storage.download_file(
                key,
                workspace / path.name
            )

        return create_result_archive(
            workspace,
            expected_count
        )
