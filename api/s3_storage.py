from pathlib import Path
from botocore.exceptions import ClientError
from api.storage import validate_storage_key


class S3FileStorage:

    def __init__(self, bucket: str, client):
        self._bucket = bucket
        self._client = client

    def put_file(self, key: str, source: Path) -> None:
        validate_storage_key(key)

        self._client.upload_file(
            Filename=str(source),
            Bucket=self._bucket,
            Key=key
        )

    def download_file(self, key: str, destination: Path) -> None:
        validate_storage_key(key)

        destination.parent.mkdir(parents=True, exist_ok=True)

        try:
            self._client.download_file(
                Bucket=self._bucket,
                Key=key,
                Filename=str(destination)
            )

        except ClientError as error:
            if error.response["Error"]["Code"] in (
                    "404", "NoSuchKey", "NotFound"
            ):
                raise FileNotFoundError(key) from error

            raise

    def list_files(self, prefix: str) -> list[str]:
        validate_storage_key(prefix)

        directory_prefix = prefix + "/"
        paginator = self._client.get_paginator("list_objects_v2")

        keys = []

        for page in paginator.paginate(
                Bucket=self._bucket,
                Prefix=directory_prefix,
                Delimiter="/"
        ):
            for item in page.get("Contents", []):
                key = item["Key"]

                if key != directory_prefix:
                    keys.append(key)

        return sorted(keys)

    def delete_prefix(self, prefix: str) -> None:
        validate_storage_key(prefix)

        paginator = self._client.get_paginator("list_objects_v2")

        objects = []

        for page in paginator.paginate(
                Bucket=self._bucket,
                Prefix=prefix + "/"
        ):
            for item in page.get("Contents", []):
                objects.append({"Key": item["Key"]})

        for index in range(0, len(objects), 1000):
            response = self._client.delete_objects(
                Bucket=self._bucket,
                Delete={
                    "Objects": objects[index:index + 1000],
                    "Quiet": True
                }
            )

            if response.get("Errors"):
                raise RuntimeError("Failed to delete storage objects")
