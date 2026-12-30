from api.job_repository import JobRepository
from api.job_store import JobStore
from api.postgres_job_store import PostgresJobStore


def create_job_repository(backend: str) -> JobRepository:
    if backend == "memory":
        return JobStore()

    if backend == "postgres":
        return PostgresJobStore()

    raise ValueError("Unsupported storage backend")