import pytest
import image_benchmark

from pathlib import Path
from PIL import Image

from image_benchmark import (
    benchmark_images,
    benchmark_images_median
)

from task_schedule import TaskScheduler


def test_benchmark_images(tmp_path: Path) -> None:
    source = tmp_path / "image.png"

    Image.new("RGB", (1200, 900), "red").save(source)

    duration = benchmark_images(
        [source], 1, TaskScheduler.run_concurrent
    )

    assert duration > 0
    assert source.exists()


def test_image_benchmark_median(monkeypatch) -> None:
    durations = iter([3.0, 10.0, 4.0])

    monkeypatch.setattr(
        image_benchmark,
        "benchmark_images",
        lambda *args: next(durations)
    )

    result = benchmark_images_median(
        [Path("image.png")],
        1,
        TaskScheduler.run_concurrent,
        repeats=3
    )

    assert result == 4.0


def test_benchmark_empty_sources() -> None:
    with pytest.raises(ValueError):
        benchmark_images(
            [], 1, TaskScheduler.run_concurrent
        )


def test_invalid_repeats() -> None:
    with pytest.raises(ValueError):
        benchmark_images_median(
            [], 1, TaskScheduler.run_concurrent,
            repeats=0
        )
