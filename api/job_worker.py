import logging
from pathlib import Path

from api.job import Job
from api.job_repository import JobRepository
from api.job_service import JobService
from api.postgres_job_queue import PostgresJobQueue
from benchmark_storage import load_benchmark_results
from time import perf_counter
from api.job_outcome import JobOutcome
from api.lease_heartbeat import LeaseHeartbeat
from pathlib import PurePosixPath
from tempfile import TemporaryDirectory

from api.storage import FileStorage, validate_storage_key
from api.storage_factory import create_file_storage

logger = logging.getLogger(__name__)


class JobWorker:

    def __init__(
            self,
            worker_id: str,
            queue: PostgresJobQueue,
            store: JobRepository,
            project_root: Path,
            storage: FileStorage | None = None
    ):
        self._worker_id = worker_id
        self._queue = queue
        self._store = store
        self._service = JobService(store)
        self._project_root = project_root.resolve()

        self._storage = (
            storage
            if storage is not None
            else create_file_storage(self._project_root)
        )

    def _validate_source_keys(
            self,
            source_keys: tuple[str, ...],
            cleanup_prefix: str | None
    ) -> None:

        if cleanup_prefix is not None:
            validate_storage_key(cleanup_prefix)

            input_prefix = PurePosixPath(cleanup_prefix)

            if input_prefix.parent != PurePosixPath(
                    "image_data/uploads"
            ):
                raise ValueError("Invalid upload directory")

        else:
            input_prefix = PurePosixPath("image_data/input")

        if not source_keys:
            raise ValueError("Invalid image sources")

        for key in source_keys:
            validate_storage_key(key)

            if PurePosixPath(key).parent != input_prefix:
                raise ValueError("Invalid image source")

    def _download_sources(
            self,
            source_keys: tuple[str, ...],
            input_dir: Path
    ) -> list[Path]:

        sources = []

        for index, key in enumerate(source_keys):
            destination = (
                    input_dir / str(index) / PurePosixPath(key).name
            )

            self._storage.download_file(key, destination)

            sources.append(destination)

        return sources

    def _publish_outputs(
            self,
            output_dir: Path,
            output_prefix: str,
            expected_count: int
    ) -> None:

        validate_storage_key(output_prefix)

        files = sorted(
            file
            for file in output_dir.glob("*.webp")
            if file.is_file() and not file.is_symlink()
        )

        if expected_count <= 0 or len(files) != expected_count:
            raise ValueError("Output image count mismatch")

        for file in files:
            key = output_prefix + "/" + file.name

            self._storage.put_file(key, file)

    def run_once(self) -> Job | None:

        request = self._queue.claim(self._worker_id)

        if request is None:
            return None

        cleanup_prefix = None
        start = perf_counter()

        with LeaseHeartbeat(self._queue, request) as heartbeat:

            try:
                job = self._store.get(request.job_id)

                if job is None:
                    raise ValueError("Job not found")

                self._validate_source_keys(
                    request.source_paths,
                    request.cleanup_input_dir
                )

                cleanup_prefix = request.cleanup_input_dir

                benchmark_path = (
                        self._project_root / "image_benchmark_results.json"
                )

                results = (
                    load_benchmark_results(benchmark_path)
                    if benchmark_path.exists()
                    else []
                )

                with TemporaryDirectory(
                        prefix="taskflow-worker-"
                ) as temp_dir:

                    workspace = Path(temp_dir)

                    sources = self._download_sources(
                        request.source_paths,
                        workspace / "input"
                    )

                    output_dir = workspace / "output"

                    outcome = self._service.process(
                        job,
                        sources,
                        output_dir,
                        results
                    )

                    if outcome.error is None and outcome.failed_images == 0:
                        output_prefix = (
                                "image_data/output/"
                                + request.job_id
                                + "/"
                                + request.claim_token
                        )

                        self._publish_outputs(
                            output_dir,
                            output_prefix,
                            job.total_images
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

        if cleanup_prefix is not None:
            try:
                self._storage.delete_prefix(cleanup_prefix)

            except Exception:
                logger.exception("Failed to clean up input files")

        return result
