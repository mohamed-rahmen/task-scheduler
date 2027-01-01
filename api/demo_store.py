"""Owner-scoped repository and atomic admission control for public demo jobs."""
import logging
import re
from pathlib import Path
from time import time
from uuid import uuid4

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from api.database import get_connection
from api.job import Job
from api.postgres_job_store import PostgresJobStore

logger = logging.getLogger(__name__)
HEX_ID = re.compile(r"[0-9a-f]{32}")
# All demo API instances sharing a database use the same transaction lock.
ADMISSION_LOCK = 891035510
PER_OWNER_HOUR = 8
GLOBAL_HOUR = 40
GLOBAL_ACTIVE = 4


class DemoBusy(Exception):
    pass


class DemoStore:
    def __init__(self, connection_factory=get_connection):
        self.connect = connection_factory

    def _check_quota(self, connection, owner: str):
        counts = connection.execute(
            """
            SELECT
              count(*) FILTER (WHERE status IN ('pending','running')),
              count(*) FILTER (WHERE demo_owner = %s AND status IN ('pending','running')),
              count(*) FILTER (WHERE created_at > CURRENT_TIMESTAMP - INTERVAL '1 hour'),
              count(*) FILTER (WHERE demo_owner = %s
                  AND created_at > CURRENT_TIMESTAMP - INTERVAL '1 hour')
            FROM jobs WHERE demo_owner IS NOT NULL
            """, (owner, owner)
        ).fetchone()
        active, own_active, recent, own_recent = counts
        if own_active:
            raise DemoBusy("Wait for your current job to finish.")
        if own_recent >= PER_OWNER_HOUR:
            raise DemoBusy("Session limit reached. Try again later.")
        if active >= GLOBAL_ACTIVE or recent >= GLOBAL_HOUR:
            raise DemoBusy("The demo is busy. Try again later.")

    def check_quota(self, owner: str):
        # Early rejection is advisory; enqueue repeats the check atomically.
        with self.connect() as connection:
            self._check_quota(connection, owner)

    def enqueue(self, owner: str, keys: list[str], prefix: str) -> Job:
        job = Job(job_id=uuid4().hex, total_images=len(keys))
        with self.connect() as connection:
            connection.execute("SELECT pg_advisory_xact_lock(%s)", (ADMISSION_LOCK,))
            self._check_quota(connection, owner)
            connection.execute(
                "INSERT INTO jobs (job_id, total_images, demo_owner) VALUES (%s,%s,%s)",
                (job.job_id, job.total_images, owner)
            )
            connection.execute(
                """INSERT INTO job_requests (job_id, source_paths, cleanup_input_dir)
                   VALUES (%s,%s,%s)""", (job.job_id, Jsonb(keys), prefix)
            )
        return job

    @staticmethod
    def _public_job(row: dict) -> Job:
        # Avoid leaking internal paths, filenames, and exception messages.
        if row["error"] is not None:
            row = {**row, "error": "Image processing failed."}
        return PostgresJobStore._row_to_job(row)

    def list_jobs(self, owner: str) -> list[Job]:
        with self.connect() as connection, connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """SELECT * FROM jobs WHERE demo_owner = %s
                   AND created_at > CURRENT_TIMESTAMP - INTERVAL '1 hour'
                   ORDER BY created_at, job_id""", (owner,)
            )
            return [self._public_job(row) for row in cursor.fetchall()]

    def get(self, owner: str, job_id: str) -> tuple[Job, str | None] | None:
        with self.connect() as connection, connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """SELECT j.*, r.result_token FROM jobs j
                   LEFT JOIN job_requests r ON j.job_id = r.job_id
                   WHERE j.demo_owner = %s AND j.job_id = %s
                   AND j.created_at > CURRENT_TIMESTAMP - INTERVAL '1 hour'""",
                (owner, job_id)
            )
            row = cursor.fetchone()
            return (self._public_job(row), row["result_token"]) if row else None

    def cleanup(self, storage, root: Path):
        """Expire old demo rows; never remove an unowned job or its referenced files."""
        with self.connect() as connection, connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """SELECT j.job_id, r.cleanup_input_dir FROM jobs j
                   LEFT JOIN job_requests r ON j.job_id = r.job_id
                   WHERE j.demo_owner IS NOT NULL
                   AND j.created_at <= CURRENT_TIMESTAMP - INTERVAL '1 hour'
                   AND j.status IN ('completed','failed','pending')
                   LIMIT 100 FOR UPDATE OF j SKIP LOCKED"""
            )
            for row in cursor.fetchall():
                job_id, prefix = row["job_id"], row["cleanup_input_dir"]
                try:
                    if not HEX_ID.fullmatch(job_id):
                        raise ValueError("Unexpected job ID")
                    if prefix:
                        if not re.fullmatch(r"image_data/uploads/[0-9a-f]{32}", prefix):
                            raise ValueError("Unexpected input prefix")
                        storage.delete_prefix(prefix)
                    storage.delete_prefix("image_data/output/" + job_id)
                except (OSError, ValueError):
                    logger.exception("Demo cleanup failed; will retry")
                    continue
                cursor.execute("DELETE FROM jobs WHERE job_id = %s", (job_id,))

        # Reclaim crash leftovers only in the dedicated public storage volume.
        # Never look at user folders, and preserve prefixes of every DB job.
        with self.connect() as connection:
            referenced_uploads = {
                row[0] for row in connection.execute(
                    "SELECT cleanup_input_dir FROM job_requests WHERE cleanup_input_dir IS NOT NULL"
                ).fetchall()
            }
            referenced_outputs = {
                "image_data/output/" + row[0] for row in connection.execute(
                    "SELECT job_id FROM jobs"
                ).fetchall()
            }
            for directory, referenced in (
                ("image_data/uploads", referenced_uploads),
                ("image_data/output", referenced_outputs),
            ):
                parent = root / directory
                if not parent.is_dir() or parent.is_symlink():
                    continue
                for child in parent.iterdir():
                    if child.is_symlink() or not child.is_dir() or not HEX_ID.fullmatch(child.name):
                        continue
                    prefix = directory + "/" + child.name
                    try:
                        if prefix not in referenced and time() - child.stat().st_mtime > 7200:
                            storage.delete_prefix(prefix)
                    except (OSError, ValueError):
                        logger.exception("Demo orphan cleanup failed; will retry")
