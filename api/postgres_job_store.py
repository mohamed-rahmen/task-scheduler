from uuid import uuid4
from psycopg.rows import dict_row

from api.database import get_connection
from api.job import Job, JobStatus
from math import isfinite


class PostgresJobStore:

    def __init__(self, connection_factory=get_connection):
        self._connection_factory = connection_factory

    @staticmethod
    def _row_to_job(row: dict) -> Job:
        return Job(
            job_id=row["job_id"],
            total_images=row["total_images"],
            status=JobStatus(row["status"]),
            completed_images=row["completed_images"],
            failed_images=row["failed_images"],
            duration=row["duration"],
            error=row["error"]
        )

    def create(self, total_images: int) -> Job:
        if total_images <= 0:
            raise ValueError("Invalid number of images")

        job_id = uuid4().hex

        with self._connection_factory() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    INSERT INTO jobs (job_id, total_images)
                    VALUES (%s, %s)
                    RETURNING *
                    """,
                    (job_id, total_images)
                )

                return self._row_to_job(cursor.fetchone())

    def get(self, job_id: str) -> Job | None:
        with self._connection_factory() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    "SELECT * FROM jobs WHERE job_id = %s",
                    (job_id,)
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                return self._row_to_job(row)

    def list_jobs(self) -> list[Job]:
        with self._connection_factory() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    "SELECT * FROM jobs ORDER BY created_at, job_id"
                )

                return [
                    self._row_to_job(row)
                    for row in cursor.fetchall()
                ]

    def _get_locked_job(self, cursor, job_id: str) -> Job:
        cursor.execute(
            "SELECT * FROM jobs WHERE job_id = %s FOR UPDATE",
            (job_id,)
        )

        row = cursor.fetchone()

        if row is None:
            raise KeyError(job_id)

        return self._row_to_job(row)

    def start(self, job_id: str) -> Job:
        with self._connection_factory() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                job = self._get_locked_job(cursor, job_id)

                if job.status != JobStatus.PENDING:
                    raise ValueError("Job must be pending")

                cursor.execute(
                    """
                    UPDATE jobs
                    SET status = %s
                    WHERE job_id = %s
                    RETURNING *
                    """,
                    (JobStatus.RUNNING.value, job_id)
                )

                return self._row_to_job(cursor.fetchone())

    def _save_result(
            self,
            cursor,
            job_id: str,
            status: JobStatus,
            completed_images: int,
            failed_images: int,
            duration: float | None,
            error: str | None
    ) -> Job:

        if duration is not None:
            if not isfinite(duration) or duration < 0:
                raise ValueError("Invalid duration")

        cursor.execute(
            """
            UPDATE jobs
            SET status = %s,
                completed_images = %s,
                failed_images = %s,
                duration = %s,
                error = %s
            WHERE job_id = %s
            RETURNING *
            """,
            (
                status.value,
                completed_images,
                failed_images,
                duration,
                error,
                job_id
            )
        )

        return self._row_to_job(cursor.fetchone())

    def finish(
            self,
            job_id: str,
            completed_images: int,
            failed_images: int,
            duration: float
    ) -> Job:

        with self._connection_factory() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:

                job = self._get_locked_job(cursor, job_id)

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

                return self._save_result(
                    cursor,
                    job_id,
                    status,
                    completed_images,
                    failed_images,
                    duration,
                    None
                )

    def fail(
            self,
            job_id: str,
            error: str,
            completed_images: int = 0,
            failed_images: int = 0,
            duration: float | None = None
    ) -> Job:

        with self._connection_factory() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:

                job = self._get_locked_job(cursor, job_id)

                if job.status not in (
                        JobStatus.PENDING,
                        JobStatus.RUNNING
                ):
                    raise ValueError("Job is already finished")

                if completed_images < 0 or failed_images < 0:
                    raise ValueError("Invalid image counts")

                if completed_images + failed_images > job.total_images:
                    raise ValueError("Image count mismatch")

                return self._save_result(
                    cursor,
                    job_id,
                    JobStatus.FAILED,
                    completed_images,
                    failed_images,
                    duration,
                    error
                )

    def get_result_token(self, job_id: str) -> str | None:
        with self._connection_factory() as connection:
            row = connection.execute(
                """
                SELECT result_token
                FROM job_requests
                WHERE job_id = %s
                """,
                (job_id,)
            ).fetchone()

            if row is None:
                return None

            return row[0]
