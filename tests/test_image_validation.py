import pytest
from PIL import Image

import api.image_validation as validation
from api.image_validation import validate_image


@pytest.mark.parametrize("image_format", ["JPEG", "PNG"])
def test_validate_supported_image(tmp_path, image_format):
    path = tmp_path / "image"

    Image.new("RGB", (100, 100)).save(
        path, format=image_format
    )

    assert validate_image(path) == image_format


def test_validate_invalid_image(tmp_path):
    path = tmp_path / "fake.jpg"
    path.write_text("This is not an image")

    with pytest.raises(ValueError, match="Invalid image file"):
        validate_image(path)


def test_validate_unsupported_format(tmp_path):
    path = tmp_path / "image.gif"
    Image.new("RGB", (100, 100)).save(path)

    with pytest.raises(ValueError, match="Unsupported image format"):
        validate_image(path)


def test_validate_large_file(tmp_path, monkeypatch):
    path = tmp_path / "image.png"
    Image.new("RGB", (100, 100)).save(path)

    monkeypatch.setattr(validation, "MAX_FILE_SIZE", 1)

    with pytest.raises(ValueError, match="Image file is too large"):
        validate_image(path)


def test_validate_large_resolution(tmp_path, monkeypatch):
    path = tmp_path / "image.png"
    Image.new("RGB", (100, 100)).save(path)

    monkeypatch.setattr(validation, "MAX_PIXELS", 100)

    with pytest.raises(ValueError, match="Image resolution is too large"):
        validate_image(path)
