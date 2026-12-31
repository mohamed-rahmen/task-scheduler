import logging
from pathlib import Path
from uuid import uuid4

from api.storage import FileStorage, validate_storage_key

logger = logging.getLogger(__name__)


def publish_job_inputs(
        storage: FileStorage,
        sources: list[Path]
) -> tuple[list[str], str]:
    if not sources:
        raise ValueError("No input files")

    prefix = "image_data/uploads/" + uuid4().hex

    keys = [
        prefix + "/" + source.name
        for source in sources
    ]

    if len({key.casefold() for key in keys}) != len(keys):
        raise ValueError("Duplicate file names")

    for key in keys:
        validate_storage_key(key)

    try:
        for key, source in zip(keys, sources):
            storage.put_file(key, source)

    except Exception:
        try:
            storage.delete_prefix(prefix)

        except Exception:
            logger.exception("Input cleanup failed")

        raise

    return keys, prefix
