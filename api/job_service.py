import logging
from pathlib import Path
from threading import Lock
from time import perf_counter
import shutil
from api.job import Job
from api.job_repository import JobRepository
from benchmark_result import BenchmarkResult
from batched_executor import run_batched_adaptive
from image_task_factory import create_image_tasks
from fifo_strategy import FifoStrategy
from worker import Worker
from task_status import TaskStatus
from resource_limits import detect_resource_limits

logger = logging.getLogger(__name__)


class JobService:

    def __init__(self, store: JobRepository):
        self._store = store
        self._execution_lock = Lock()

    def execute(
            self,
            job_id: str,
            sources: list[Path],
            output_dir: Path,
            results: list[BenchmarkResult]
    ) -> Job:

        with self._execution_lock:
            job = self._store.start(job_id)

            start = perf_counter()
            tasks = []

            try:
                if len(sources) != job.total_images:
                    raise ValueError("Image count mismatch")

                tasks = create_image_tasks(sources, output_dir)

                run_batched_adaptive(
                    tasks,
                    results,
                    "resize-webp-800",
                    FifoStrategy,
                    Worker,
                    batch_size=32,
                    allow_fallback=True,
                    limits=detect_resource_limits()
                )

                completed = sum(
                    task.status == TaskStatus.COMPLETED
                    for task in tasks
                )

                failed = sum(
                    task.status == TaskStatus.FAILED
                    for task in tasks
                )

                return self._store.finish(
                    job_id,
                    completed,
                    failed,
                    perf_counter() - start
                )

            except Exception:
                logger.exception("Job execution failed")

                completed = sum(
                    task.status == TaskStatus.COMPLETED
                    for task in tasks
                )

                failed = sum(
                    task.status == TaskStatus.FAILED
                    for task in tasks
                )

                return self._store.fail(
                    job_id,
                    "Job execution failed",
                    completed_images=completed,
                    failed_images=failed,
                    duration=perf_counter() - start
                )

    def execute_uploaded(
            self,
            job_id: str,
            sources: list[Path],
            input_dir: Path,
            output_dir: Path,
            results: list[BenchmarkResult]
    ) -> Job:

        try:
            return self.execute(
                job_id,
                sources,
                output_dir,
                results
            )
        finally:
            shutil.rmtree(input_dir, ignore_errors=True)
