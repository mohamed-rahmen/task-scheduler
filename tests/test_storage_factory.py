import pytest

from api.storage_factory import create_file_storage


def test_default_storage_root(tmp_path, monkeypatch):
    monkeypatch.delenv("TASKFLOW_FILE_STORAGE", raising=False)
    monkeypatch.delenv("TASKFLOW_STORAGE_ROOT", raising=False)

    source = tmp_path / "source.txt"
    source.write_bytes(b"TaskFlow")

    root = tmp_path / "project"

    storage = create_file_storage(root)
    storage.put_file("uploads/file.txt", source)

    assert (root / "uploads/file.txt").exists()


def test_configured_storage_root(tmp_path, monkeypatch):
    root = tmp_path / "shared"

    monkeypatch.setenv("TASKFLOW_FILE_STORAGE", "local")
    monkeypatch.setenv("TASKFLOW_STORAGE_ROOT", str(root))

    source = tmp_path / "source.txt"
    source.write_bytes(b"TaskFlow")

    storage = create_file_storage(tmp_path / "project")
    storage.put_file("uploads/file.txt", source)

    assert (root / "uploads/file.txt").exists()


def test_unsupported_storage(tmp_path, monkeypatch):
    monkeypatch.setenv("TASKFLOW_FILE_STORAGE", "invalid")

    with pytest.raises(ValueError):
        create_file_storage(tmp_path)
