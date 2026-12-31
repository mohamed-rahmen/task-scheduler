import boto3
import pytest
from moto import mock_aws

from api.s3_storage import S3FileStorage


@pytest.fixture
def s3_storage():
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1")

        bucket = "taskflow-test-bucket"
        client.create_bucket(Bucket=bucket)

        yield S3FileStorage(bucket, client)


def test_s3_storage_round_trip(s3_storage, tmp_path):
    source = tmp_path / "source.txt"
    source.write_bytes(b"TaskFlow")

    key = "uploads/job1/file.txt"

    s3_storage.put_file(key, source)

    destination = tmp_path / "download" / "file.txt"

    s3_storage.download_file(key, destination)

    assert destination.read_bytes() == b"TaskFlow"


def test_s3_list_files(s3_storage, tmp_path):
    source = tmp_path / "source.txt"
    source.write_bytes(b"test")

    s3_storage.put_file("job/b.txt", source)
    s3_storage.put_file("job/a.txt", source)
    s3_storage.put_file("job/nested/c.txt", source)

    assert s3_storage.list_files("job") == [
        "job/a.txt",
        "job/b.txt"
    ]


def test_s3_delete_prefix(s3_storage, tmp_path):
    source = tmp_path / "source.txt"
    source.write_bytes(b"test")

    s3_storage.put_file("job1/a.txt", source)
    s3_storage.put_file("job1/nested/b.txt", source)
    s3_storage.put_file("job10/c.txt", source)

    s3_storage.delete_prefix("job1")

    assert s3_storage.list_files("job1") == []
    assert s3_storage.list_files("job1/nested") == []
    assert s3_storage.list_files("job10") == [
        "job10/c.txt"
    ]


def test_s3_missing_prefix(s3_storage):
    assert s3_storage.list_files("missing") == []

    s3_storage.delete_prefix("missing")


def test_s3_missing_file(s3_storage, tmp_path):
    with pytest.raises(FileNotFoundError):
        s3_storage.download_file(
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
def test_s3_invalid_storage_key(s3_storage, tmp_path, key):
    source = tmp_path / "source.txt"
    source.write_bytes(b"test")

    with pytest.raises(ValueError):
        s3_storage.put_file(key, source)

    with pytest.raises(ValueError):
        s3_storage.download_file(key, tmp_path / "result.txt")

    with pytest.raises(ValueError):
        s3_storage.list_files(key)

    with pytest.raises(ValueError):
        s3_storage.delete_prefix(key)


def test_s3_pagination_and_batch_delete():
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1")

        bucket = "taskflow-pagination-test"
        client.create_bucket(Bucket=bucket)

        storage = S3FileStorage(bucket, client)

        expected_keys = [
            f"job/{index:04d}.txt"
            for index in range(1001)
        ]

        for key in expected_keys:
            client.put_object(
                Bucket=bucket,
                Key=key,
                Body=b"test"
            )

        assert storage.list_files("job") == expected_keys

        storage.delete_prefix("job")

        assert storage.list_files("job") == []
