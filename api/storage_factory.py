import os
from pathlib import Path

import boto3

from api.storage import FileStorage
from api.local_storage import LocalFileStorage
from api.s3_storage import S3FileStorage


def create_file_storage(project_root: Path) -> FileStorage:
    backend = os.getenv("TASKFLOW_FILE_STORAGE", "local")

    if backend == "local":
        configured_root = os.getenv("TASKFLOW_STORAGE_ROOT")
        root = Path(configured_root) if configured_root else project_root

        return LocalFileStorage(root)

    if backend == "s3":
        bucket = os.getenv("TASKFLOW_S3_BUCKET", "").strip()

        if not bucket:
            raise ValueError("TASKFLOW_S3_BUCKET is required")

        client = boto3.client("s3")

        return S3FileStorage(bucket, client)

    raise ValueError("Unsupported file storage: " + backend)
