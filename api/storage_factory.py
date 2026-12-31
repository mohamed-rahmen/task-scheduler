import os
from pathlib import Path

from api.storage import FileStorage
from api.local_storage import LocalFileStorage


def create_file_storage(project_root: Path) -> FileStorage:

    backend = os.getenv("TASKFLOW_FILE_STORAGE", "local")

    if backend == "local":
        configured_root = os.getenv("TASKFLOW_STORAGE_ROOT")

        root = Path(configured_root) if configured_root else project_root

        return LocalFileStorage(root)

    raise ValueError("Unsupported file storage: " + backend)