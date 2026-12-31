import pytest

from api.local_storage import LocalFileStorage


def test_storage_round_trip(tmp_path):
    storage = LocalFileStorage(tmp_path / "storage")

    source = tmp_path / "source.txt"
    source.write_bytes(b"TaskFlow")

    storage.put_file("uploads/job1/file.txt", source)

    destination = tmp_path / "download" / "file.txt"

    storage.download_file(
        "uploads/job1/file.txt",
        destination
    )

    assert destination.read_bytes() == b"TaskFlow"


def test_list_files(tmp_path):
    storage = LocalFileStorage(tmp_path / "storage")

    source = tmp_path / "source.txt"
    source.write_bytes(b"test")

    storage.put_file("job/b.txt", source)
    storage.put_file("job/a.txt", source)
    storage.put_file("job/nested/c.txt", source)

    assert storage.list_files("job") == [
        "job/a.txt",
        "job/b.txt"
    ]


def test_delete_prefix(tmp_path):
    storage = LocalFileStorage(tmp_path / "storage")

    source = tmp_path / "source.txt"
    source.write_bytes(b"test")

    storage.put_file("job1/a.txt", source)
    storage.put_file("job2/b.txt", source)

    storage.delete_prefix("job1")

    assert storage.list_files("job1") == []
    assert storage.list_files("job2") == [
        "job2/b.txt"
    ]


def test_missing_prefix(tmp_path):
    storage = LocalFileStorage(tmp_path / "storage")

    assert storage.list_files("missing") == []

    storage.delete_prefix("missing")


def test_missing_file(tmp_path):
    storage = LocalFileStorage(tmp_path / "storage")

    with pytest.raises(FileNotFoundError):
        storage.download_file(
            "missing.txt",
            tmp_path / "result.txt"
        )


@pytest.mark.parametrize("key", [
    "",
    "../outside.txt",
    "uploads/../outside.txt",
    "/absolute.txt",
    "C:/outside.txt",
    "uploads\\outside.txt",
    "uploads//outside.txt",
    "uploads/.. /outside.txt",
    "uploads/file.txt.",
    "uploads/\x00file.txt"
])
def test_invalid_storage_key(tmp_path, key):
    storage = LocalFileStorage(tmp_path / "storage")

    source = tmp_path / "source.txt"
    source.write_bytes(b"test")

    with pytest.raises(ValueError):
        storage.put_file(key, source)
