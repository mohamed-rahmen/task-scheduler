import pytest

from pathlib import Path
from PIL import Image
from image_workloads import resize_to_webp


def test_resize_to_webp(tmp_path: Path) -> None:
    source = tmp_path / "original.png"
    destination = tmp_path / "output.webp"

    Image.new("RGB", (1200, 900), "red").save(source)

    resize_to_webp(source, destination)

    assert destination.exists()

    with Image.open(destination) as image:
        assert image.size == (800, 600)
        assert image.format == "WEBP"

    with Image.open(source) as image:
        assert image.size == (1200, 900)


def test_same_source_and_destination(tmp_path: Path) -> None:
    source = tmp_path / "original.png"

    Image.new("RGB", (1200, 900), "red").save(source)

    with pytest.raises(ValueError):
        resize_to_webp(source, source)