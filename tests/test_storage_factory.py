import pytest
import boto3
from moto import mock_aws

from api.s3_storage import S3FileStorage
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


def test_s3_storage_backend(tmp_path, monkeypatch):
    monkeypatch.setenv("TASKFLOW_FILE_STORAGE", "s3")
    monkeypatch.setenv("TASKFLOW_S3_BUCKET", "taskflow-test")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")

    with mock_aws():
        client = boto3.client("s3")
        client.create_bucket(Bucket="taskflow-test")

        storage = create_file_storage(tmp_path)

        assert isinstance(storage, S3FileStorage)

        source = tmp_path / "source.txt"
        source.write_bytes(b"TaskFlow")

        storage.put_file("uploads/file.txt", source)

        response = client.get_object(
            Bucket="taskflow-test",
            Key="uploads/file.txt"
        )

        assert response["Body"].read() == b"TaskFlow"


def test_s3_missing_bucket(tmp_path, monkeypatch):
    monkeypatch.setenv("TASKFLOW_FILE_STORAGE", "s3")
    monkeypatch.delenv("TASKFLOW_S3_BUCKET", raising=False)

    with pytest.raises(ValueError, match="TASKFLOW_S3_BUCKET"):
        create_file_storage(tmp_path)
