from typing import Protocol
from api.job import Job


class JobRepository(Protocol):

    def create(self, total_images: int) -> Job:
        ...

    def get(self, job_id: str) -> Job | None:
        ...

    def list_jobs(self) -> list[Job]:
        ...

    def start(self, job_id: str) -> Job:
        ...

    def finish(
            self,
            job_id: str,
            completed_images: int,
            failed_images: int,
            duration: float
    ) -> Job:
        ...

    def fail(
            self,
            job_id: str,
            error: str,
            completed_images: int = 0,
            failed_images: int = 0,
            duration: float | None = None
    ) -> Job:
        ...

    def get_result_token(self, job_id: str) -> str | None:
        ...
