from functools import partial
from pathlib import Path
from PIL import Image
from task import Task
from image_workloads import resize_to_webp


def create_image_tasks(
        sources: list[Path],
        output_dir: Path
) -> list[Task]:
    tasks: list[Task] = []

    for i, source in enumerate(sources):
        destination = output_dir / (
                str(i) + "-" + source.stem + ".webp"
        )

        function = partial(
            resize_to_webp,
            source,
            destination
        )

        task = Task(
            "Image-" + str(i),
            1.0,
            1,
            function,
            operation_key=get_image_operation_key(source)
        )

        tasks.append(task)

    return tasks


def find_image_sources(input_dir: Path) -> list[Path]:
    return sorted([
        path for path in input_dir.iterdir()
        if path.is_file()
           and path.suffix.lower() in [".jpg", ".jpeg", ".png"]
    ])


def get_image_operation_key(source: Path) -> str:
    try:
        with Image.open(source) as image:
            width, height = image.size
            image_format = image.format or "UNKNOWN"

    except OSError:
        return "resize-webp-800:unknown"

    pixels = width * height

    if pixels <= 2_000_000:
        size_group = "small"
    elif pixels <= 6_000_000:
        size_group = "medium"
    else:
        size_group = "large"

    return (
            "resize-webp-800:"
            + image_format
            + ":"
            + size_group
    )


def repeat_image_sources(
        sources: list[Path],
        num_images: int
) -> list[Path]:
    if not sources:
        raise ValueError("No source images")

    if num_images <= 0:
        raise ValueError("Number of images must be positive")

    return [
        sources[i % len(sources)]
        for i in range(num_images)
    ]
