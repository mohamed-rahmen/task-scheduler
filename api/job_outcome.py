from dataclasses import dataclass


@dataclass(frozen=True)
class JobOutcome:
    completed_images: int
    failed_images: int
    duration: float
    error: str | None = None