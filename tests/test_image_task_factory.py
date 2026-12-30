from pathlib import Path
from PIL import Image
import pytest
from image_task_factory import get_image_operation_key
from image_task_factory import create_image_tasks
from task_schedule import TaskScheduler
from task_status import TaskStatus
from fifo_strategy import FifoStrategy
from worker import Worker
from image_task_factory import (
    find_image_sources,
    repeat_image_sources
)


def test_image_tasks_parallel(tmp_path: Path) -> None:
    sources = []

    for i in range(2):
        source = tmp_path / (str(i) + ".png")

        Image.new("RGB", (1200, 900), "red").save(source)

        sources.append(source)

    output_dir = tmp_path / "output"

    tasks = create_image_tasks(sources, output_dir)

    assert len(tasks) == 2
    assert not output_dir.exists()

    scheduler = TaskScheduler(FifoStrategy(), Worker())

    for task in tasks:
        scheduler.add_task(task)

    executed = scheduler.run_parallel(2)

    assert len(executed) == 2

    assert all(
        task.status == TaskStatus.COMPLETED
        for task in executed
    )

    assert len(list(output_dir.glob("*.webp"))) == 2


@pytest.mark.parametrize("size, image_format, expected", [
    ((1000, 1000), "JPEG", "resize-webp-800:JPEG:small"),
    ((2000, 1500), "PNG", "resize-webp-800:PNG:medium"),
    ((3000, 2400), "JPEG", "resize-webp-800:JPEG:large")
])
def test_image_operation_key(
        tmp_path, size, image_format, expected
) -> None:
    source = tmp_path / "image"

    Image.new("RGB", size).save(
        source, format=image_format
    )

    assert get_image_operation_key(source) == expected


def test_find_image_sources(tmp_path: Path) -> None:
    (tmp_path / "b.PNG").touch()
    (tmp_path / "a.jpg").touch()
    (tmp_path / "notes.txt").touch()
    (tmp_path / "folder.jpg").mkdir()

    sources = find_image_sources(tmp_path)

    assert sources == [
        tmp_path / "a.jpg",
        tmp_path / "b.PNG"
    ]


def test_repeat_image_sources() -> None:
    sources = [
        Path("A.jpg"),
        Path("B.jpg")
    ]

    repeated = repeat_image_sources(sources, 5)

    assert repeated == [
        sources[0],
        sources[1],
        sources[0],
        sources[1],
        sources[0]
    ]


@pytest.mark.parametrize("sources, count", [
    ([], 5),
    ([Path("A.jpg")], 0)
])
def test_invalid_repeat_sources(sources, count) -> None:
    with pytest.raises(ValueError):
        repeat_image_sources(sources, count)
