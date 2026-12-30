from threading import Lock
from uuid import uuid4
from dataclasses import replace
from api.job import JobStatus
from api.job import Job
from math import isfinite


class JobStore:

    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._lock = Lock()

    def create(self, total_images: int) -> Job:
        if total_images <= 0:
            raise ValueError("Number of images must be positive")

        job = Job(
            job_id=uuid4().hex,
            total_images=total_images
        )

        with self._lock:
            self._jobs[job.job_id] = job

        return job

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def start(self, job_id: str) -> Job:
        with self._lock:
            job = self._jobs[job_id]

            if job.status != JobStatus.PENDING:
                raise ValueError("Job must be pending")

            updated_job = replace(
                job,
                status=JobStatus.RUNNING
            )

            self._jobs[job_id] = updated_job

            return updated_job

    def finish(
            self,
            job_id: str,
            completed_images: int,
            failed_images: int,
            duration: float
    ) -> Job:

        with self._lock:

            job = self._jobs[job_id]

            if job.status != JobStatus.RUNNING:
                raise ValueError("Job must be running")

            if completed_images < 0 or failed_images < 0:
                raise ValueError("Invalid image counts")

            if completed_images + failed_images != job.total_images:
                raise ValueError("Image count mismatch")

            status = (
                JobStatus.COMPLETED
                if failed_images == 0
                else JobStatus.FAILED
            )
            if not isfinite(duration) or duration < 0:
                raise ValueError("Invalid duration")
            updated_job = replace(
                job,
                status=status,
                completed_images=completed_images,
                failed_images=failed_images,
                duration=duration
            )

            self._jobs[job_id] = updated_job

            return updated_job

    def fail(
            self,
            job_id: str,
            error: str,
            completed_images: int = 0,
            failed_images: int = 0,
            duration: float | None = None
    ) -> Job:
        with self._lock:
            job = self._jobs[job_id]

            if job.status not in (
                    JobStatus.PENDING,
                    JobStatus.RUNNING
            ):
                raise ValueError("Job is already finished")

            if completed_images < 0 or failed_images < 0:
                raise ValueError("Invalid image counts")

            if completed_images + failed_images > job.total_images:
                raise ValueError("Image count mismatch")

            if duration is not None:
                if not isfinite(duration) or duration < 0:
                    raise ValueError("Invalid duration")
            updated_job = replace(
                job,
                status=JobStatus.FAILED,
                error=error,
                completed_images=completed_images,
                failed_images=failed_images,
                duration=duration
            )

            self._jobs[job_id] = updated_job

            return updated_job

    def list_jobs(self) -> list[Job]:
        with self._lock:
            return list(self._jobs.values())

    def get_result_token(self, job_id: str) -> str | None:
        return None
