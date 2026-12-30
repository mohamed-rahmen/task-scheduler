from uuid import uuid4
from psycopg.types.json import Jsonb

from api.database import get_connection
from api.job import Job

from psycopg.rows import dict_row
from api.job_request import JobRequest
from api.job import JobStatus
from math import isfinite


class PostgresJobQueue:

    def __init__(self, connection_factory=get_connection):
        self._connection_factory = connection_factory

    def enqueue(
            self,
            source_paths: list[str],
            cleanup_input_dir: str | None = None
    ) -> Job:
        if not source_paths:
            raise ValueError("No image sources")

        job = Job(
            job_id=uuid4().hex,
            total_images=len(source_paths)
        )

        with self._connection_factory() as connection:
            connection.execute(
                """
                INSERT INTO jobs (job_id, total_images)
                VALUES (%s, %s)
                """,
                (job.job_id, job.total_images)
            )

            connection.execute(
                """
                INSERT INTO job_requests (
                    job_id, source_paths, cleanup_input_dir
                )
                VALUES (%s, %s, %s)
                """,
                (
                    job.job_id,
                    Jsonb(source_paths),
                    cleanup_input_dir
                )
            )

        return job

    def claim(
            self,
            worker_id: str,
            lease_seconds: int = 30
    ) -> JobRequest | None:

        if not worker_id.strip():
            raise ValueError("Invalid worker ID")

        if lease_seconds <= 0:
            raise ValueError("Invalid lease duration")

        claim_token = uuid4().hex

        with self._connection_factory() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(
                    """
                    SELECT j.job_id,
                           r.source_paths,
                           r.cleanup_input_dir
                    FROM jobs AS j
                    JOIN job_requests AS r
                        ON j.job_id = r.job_id
                    WHERE j.status = 'pending'
                        AND r.claimed_by IS NULL
                        AND r.attempt_count < r.max_attempts
                    ORDER BY r.enqueued_at, j.job_id
                    LIMIT 1
                    FOR UPDATE OF j SKIP LOCKED
                    """
                )

                row = cursor.fetchone()

                if row is None:
                    return None

                job_id = row["job_id"]

                cursor.execute(
                    """
                    UPDATE jobs
                    SET status = %s
                    WHERE job_id = %s
                    """,
                    (JobStatus.RUNNING.value, job_id)
                )

                cursor.execute(
                    """
                    UPDATE job_requests
                    SET claimed_by = %s,
                        claimed_at = clock_timestamp(),
                        claim_token = %s,
                        attempt_count = attempt_count + 1,
                        lease_until = clock_timestamp()
                            + (%s * INTERVAL '1 second')
                    WHERE job_id = %s
                    RETURNING attempt_count, max_attempts
                    """,
                    (worker_id, claim_token, lease_seconds, job_id)
                )

                attempt = cursor.fetchone()

                return JobRequest(
                    job_id=job_id,
                    source_paths=tuple(row["source_paths"]),
                    cleanup_input_dir=row["cleanup_input_dir"],
                    claimed_by=worker_id,
                    claim_token=claim_token,
                    attempt_count=attempt["attempt_count"],
                    max_attempts=attempt["max_attempts"]
                )

    def renew_lease(
            self,
            job_id: str,
            claim_token: str,
            lease_seconds: int = 30
    ) -> bool:

        if lease_seconds <= 0:
            raise ValueError("Invalid lease duration")

        with self._connection_factory() as connection:
            cursor = connection.execute(
                """
                UPDATE job_requests AS r
                SET lease_until = clock_timestamp()
                    + (%s * INTERVAL '1 second')
                FROM jobs AS j
                WHERE r.job_id = j.job_id
                    AND r.job_id = %s
                    AND r.claim_token = %s
                    AND j.status = 'running'
                    AND r.lease_until > clock_timestamp()
                RETURNING r.job_id
                """,
                (lease_seconds, job_id, claim_token)
            )

            return cursor.fetchone() is not None

    def finish_claim(
            self,
            job_id: str,
            claim_token: str,
            completed_images: int,
            failed_images: int,
            duration: float,
            error: str | None = None
    ) -> Job | None:

        if completed_images < 0 or failed_images < 0:
            raise ValueError("Invalid image counts")

        if not isfinite(duration) or duration < 0:
            raise ValueError("Invalid duration")

        with self._connection_factory() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:

                cursor.execute(
                    """
                    SELECT * FROM jobs
                    WHERE job_id = %s
                    FOR UPDATE
                    """,
                    (job_id,)
                )

                job = cursor.fetchone()

                if job is None or job["status"] != "running":
                    return None

                processed = completed_images + failed_images

                if processed > job["total_images"]:
                    raise ValueError("Image count mismatch")

                if error is None and processed != job["total_images"]:
                    raise ValueError("Image count mismatch")

                status = (
                    JobStatus.COMPLETED
                    if error is None and failed_images == 0
                    else JobStatus.FAILED
                )

                result_token = (
                    claim_token
                    if status == JobStatus.COMPLETED
                    else None
                )

                cursor.execute(
                    """
                    UPDATE job_requests
                    SET result_token = %s,
                        claim_token = NULL,
                        lease_until = NULL
                    WHERE job_id = %s
                        AND claim_token = %s
                        AND lease_until > clock_timestamp()
                    RETURNING job_id
                    """,
                    (result_token, job_id, claim_token)
                )

                if cursor.fetchone() is None:
                    return None

                cursor.execute(
                    """
                    UPDATE jobs
                    SET status = %s,
                        completed_images = %s,
                        failed_images = %s,
                        duration = %s,
                        error = %s
                    WHERE job_id = %s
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

                return Job(
                    job_id=job_id,
                    total_images=job["total_images"],
                    status=status,
                    completed_images=completed_images,
                    failed_images=failed_images,
                    duration=duration,
                    error=error
                )

    def recover_expired_jobs(self, limit: int = 100) -> int:

        if limit <= 0:
            raise ValueError("Invalid recovery limit")

        recovered = 0

        with self._connection_factory() as connection:
            with connection.cursor(row_factory=dict_row) as cursor:

                cursor.execute(
                    """
                    SELECT j.job_id
                    FROM jobs AS j
                    JOIN job_requests AS r
                        ON j.job_id = r.job_id
                    WHERE j.status = 'running'
                        AND r.lease_until <= clock_timestamp()
                    ORDER BY r.lease_until
                    LIMIT %s
                    FOR UPDATE OF j SKIP LOCKED
                    """,
                    (limit,)
                )

                jobs = cursor.fetchall()

                for job in jobs:
                    job_id = job["job_id"]

                    cursor.execute(
                        """
                        UPDATE job_requests
                        SET claimed_by = NULL,
                            claimed_at = NULL,
                            claim_token = NULL,
                            lease_until = NULL,
                            result_token = NULL,
                            enqueued_at = clock_timestamp()
                        WHERE job_id = %s
                            AND lease_until <= clock_timestamp()
                        RETURNING attempt_count, max_attempts
                        """,
                        (job_id,)
                    )

                    attempt = cursor.fetchone()

                    if attempt is None:
                        continue

                    exhausted = (
                            attempt["attempt_count"]
                            >= attempt["max_attempts"]
                    )

                    status = (
                        JobStatus.FAILED
                        if exhausted
                        else JobStatus.PENDING
                    )

                    error = (
                        "Maximum attempts reached"
                        if exhausted
                        else None
                    )

                    cursor.execute(
                        """
                        UPDATE jobs
                        SET status = %s,
                            completed_images = 0,
                            failed_images = 0,
                            duration = NULL,
                            error = %s
                        WHERE job_id = %s
                        """,
                        (status.value, error, job_id)
                    )

                    recovered += 1

        return recovered

