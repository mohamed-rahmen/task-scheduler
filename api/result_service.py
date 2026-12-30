import os
from pathlib import Path
from tempfile import mkstemp
from zipfile import ZipFile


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