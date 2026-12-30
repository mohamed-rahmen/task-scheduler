import logging
import shutil
from pathlib import Path

from api.job import Job
from api.job_repository import JobRepository
from api.job_service import JobService
from api.postgres_job_queue import PostgresJobQueue
from benchmark_storage import load_benchmark_results
from time import perf_counter
from api.job_outcome import JobOutcome
from api.lease_heartbeat import LeaseHeartbeat

logger = logging.getLogger(__name__)


class JobWorker:

    def __init__(
            self,
            worker_id: str,
            queue: PostgresJobQueue,
            store: JobRepository,
            project_root: Path
    ):
        self._worker_id = worker_id
        self._queue = queue
        self._store = store
        self._service = JobService(store)
        self._project_root = project_root.resolve()

    def _resolve_path(self, relative_path: str) -> Path:
        path = Path(relative_path)

        if path.anchor:
            raise ValueError("Expected relative path")

        resolved = (self._project_root / path).resolve()

        if not resolved.is_relative_to(self._project_root):
            raise ValueError("Invalid source path")

        return resolved

    def run_once(self) -> Job | None:

        request = self._queue.claim(self._worker_id)

        if request is None:
            return None

        cleanup_dir = None
        start = perf_counter()

        with LeaseHeartbeat(self._queue, request) as heartbeat:

            try:
                job = self._store.get(request.job_id)

                if job is None:
                    raise ValueError("Job not found")

                image_root = self._project_root / "image_data"

                if request.cleanup_input_dir is not None:
                    candidate = self._resolve_path(
                        request.cleanup_input_dir
                    )

                    uploads_root = (image_root / "uploads").resolve()

                    if candidate.parent != uploads_root:
                        raise ValueError("Invalid upload directory")

                    cleanup_dir = candidate
                    input_dir = candidate

                else:
                    input_dir = (image_root / "input").resolve()

                sources = [
                    self._resolve_path(path)
                    for path in request.source_paths
                ]

                if any(
                        path.parent != input_dir or not path.is_file()
                        for path in sources
                ):
                    raise ValueError("Invalid image sources")

                benchmark_path = (
                        self._project_root / "image_benchmark_results.json"
                )

                results = (
                    load_benchmark_results(benchmark_path)
                    if benchmark_path.exists()
                    else []
                )

                output_dir = (
                        image_root / "output"
                        / request.job_id
                        / request.claim_token
                )

                outcome = self._service.process(
                    job,
                    sources,
                    output_dir,
                    results
                )

            except Exception:
                logger.exception("Worker execution failed")

                outcome = JobOutcome(
                    completed_images=0,
                    failed_images=0,
                    duration=perf_counter() - start,
                    error="Worker execution failed"
                )

            if heartbeat.lost:
                logger.warning("Lease lost")
                return None

            result = self._queue.finish_claim(
                request.job_id,
                request.claim_token,
                outcome.completed_images,
                outcome.failed_images,
                outcome.duration,
                outcome.error
            )

            if result is None:
                logger.warning("Job result rejected")
                return None

        if cleanup_dir is not None:
            shutil.rmtree(cleanup_dir, ignore_errors=True)

        return result
