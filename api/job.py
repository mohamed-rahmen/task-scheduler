from dataclasses import dataclass
from enum import Enum


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(frozen=True)
class Job:
    job_id: str
    total_images: int
    status: JobStatus = JobStatus.PENDING
    completed_images: int = 0
    failed_images: int = 0
    duration: float | None = None
    error: str | None = None
