from pathlib import Path
from PIL import Image, ImageOps


def resize_to_webp(
        source: Path,
        destination: Path,
        max_size: tuple[int, int] = (800, 800)
) -> None:
    if source.resolve() == destination.resolve():
        raise ValueError("Source and destination must be different")

    destination.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(source) as original:
        image = ImageOps.exif_transpose(original)

        image.thumbnail(
            max_size,
            Image.Resampling.LANCZOS
        )

        image.save(
            destination,
            format="WEBP",
            quality=80
        )
