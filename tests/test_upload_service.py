from io import BytesIO

import pytest
from PIL import Image
from fastapi import UploadFile

import api.upload_service as upload_service
from api.upload_service import save_uploaded_images


def create_upload(filename="image.png"):
    buffer = BytesIO()

    Image.new("RGB", (100, 100)).save(
        buffer, format="PNG"
    )

    buffer.seek(0)

    return UploadFile(file=buffer, filename=filename)


def test_save_uploaded_images(tmp_path):
    files = [
        create_upload("../image.png"),
        create_upload("image.jpg")
    ]

    sources = save_uploaded_images(
        files, tmp_path / "input"
    )

    assert len(sources) == 2
    assert sources[0].name == "0.png"
    assert sources[1].name == "1.png"
    assert all(path.exists() for path in sources)


def test_cleanup_invalid_upload(tmp_path):
    files = [
        create_upload(),
        UploadFile(
            file=BytesIO(b"invalid"),
            filename="fake.png"
        )
    ]

    input_dir = tmp_path / "input"

    with pytest.raises(ValueError):
        save_uploaded_images(files, input_dir)

    assert not input_dir.exists()


def test_upload_file_count_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(upload_service, "MAX_FILES", 1)

    with pytest.raises(ValueError):
        save_uploaded_images(
            [create_upload(), create_upload()],
            tmp_path / "input"
        )


@pytest.mark.parametrize("limit", [
    "MAX_FILE_SIZE",
    "MAX_TOTAL_SIZE"
])
def test_upload_size_limit(tmp_path, monkeypatch, limit):
    monkeypatch.setattr(upload_service, limit, 1)

    input_dir = tmp_path / "input"

    with pytest.raises(ValueError):
        save_uploaded_images([create_upload()], input_dir)

    assert not input_dir.exists()
