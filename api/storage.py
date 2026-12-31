from pathlib import Path
from typing import Protocol


class FileStorage(Protocol):

    def put_file(self, key: str, source: Path) -> None:
        ...

    def download_file(self, key: str, destination: Path) -> None:
        ...

    def list_files(self, prefix: str) -> list[str]:
        ...

    def delete_prefix(self, prefix: str) -> None:
        ...


def validate_storage_key(key: str) -> None:
    if not key or "\\" in key or ":" in key or "\x00" in key:
        raise ValueError("Invalid storage key")

    parts = key.split("/")

    for part in parts:
        if part in ("", ".", "..") or part.endswith((" ", ".")):
            raise ValueError("Invalid storage key")
