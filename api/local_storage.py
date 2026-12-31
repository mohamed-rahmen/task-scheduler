import shutil
from pathlib import Path

from api.storage import validate_storage_key


class LocalFileStorage:

    def __init__(self, root: Path):
        self._root = root.resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    def _resolve_key(self, key: str) -> Path:
        validate_storage_key(key)

        path = self._root

        for part in key.split("/"):
            path = path / part

            if path.is_symlink() or path.is_junction():
                raise ValueError("Invalid storage path")

        path = path.resolve()

        if not path.is_relative_to(self._root):
            raise ValueError("Invalid storage path")

        return path

    def put_file(self, key: str, source: Path) -> None:
        destination = self._resolve_key(key)

        destination.parent.mkdir(parents=True, exist_ok=True)

        shutil.copyfile(source, destination)

    def download_file(self, key: str, destination: Path) -> None:
        source = self._resolve_key(key)

        destination.parent.mkdir(parents=True, exist_ok=True)

        shutil.copyfile(source, destination)

    def list_files(self, prefix: str) -> list[str]:
        directory = self._resolve_key(prefix)

        if not directory.exists():
            return []

        return sorted(
            prefix + "/" + file.name
            for file in directory.iterdir()
            if file.is_file() and not file.is_symlink()
        )

    def delete_prefix(self, prefix: str) -> None:
        directory = self._resolve_key(prefix)

        if directory.exists():
            shutil.rmtree(directory)
