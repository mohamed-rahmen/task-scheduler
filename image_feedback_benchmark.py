from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from statistics import median

from image_task_factory import (
    find_image_sources,
    repeat_image_sources,
    create_image_tasks
)

from benchmark_result import BenchmarkResult
from benchmark_storage import load_benchmark_results
from batched_executor import run_batched_adaptive
from fifo_strategy import FifoStrategy
from worker import Worker
from task_status import TaskStatus
from resource_limits import ResourceLimits, detect_resource_limits


def run_once(
        sources: list[Path],
        results: list[BenchmarkResult],
        limits: ResourceLimits,
        enable_feedback: bool
) -> float:
    with TemporaryDirectory() as temp_dir:
        tasks = create_image_tasks(sources, Path(temp_dir))

        start = perf_counter()

        reports, executed = run_batched_adaptive(
            tasks, results, "resize-webp-800",
            FifoStrategy, Worker,
            batch_size=32,
            limits=limits,
            enable_feedback=enable_feedback
        )

        duration = perf_counter() - start

        if len(executed) != len(tasks) or not all(
                task.status == TaskStatus.COMPLETED
                for task in executed
        ):
            raise RuntimeError("Execution failed")

        print("Feedback: " + str(enable_feedback)
              + " | Time: " + str(duration)
              + " | Plans: " + str([
            (r.plan.execution_method, r.plan.num_workers)
            for r in reports
        ]))

        return duration


if __name__ == "__main__":
    sources = find_image_sources(Path("image_data/input"))

    sources = repeat_image_sources(sources, 512)

    results = load_benchmark_results("image_benchmark_results.json")

    limits = detect_resource_limits()

    with_feedback = []
    without_feedback = []

    for i in range(3):

        if i % 2 == 0:
            without_feedback.append(
                run_once(sources, results, limits, False)
            )

            with_feedback.append(
                run_once(sources, results, limits, True)
            )

        else:
            with_feedback.append(
                run_once(sources, results, limits, True)
            )

            without_feedback.append(
                run_once(sources, results, limits, False)
            )

    adaptive_time = median(with_feedback)
    fixed_time = median(without_feedback)

    speedup = fixed_time / adaptive_time

    improvement = (1 - adaptive_time / fixed_time) * 100

    print("\nWithout feedback: " + str(fixed_time))
    print("With feedback: " + str(adaptive_time))
    print("SpeedUp: " + str(speedup))
    print("Improvement: " + str(improvement) + "%")
