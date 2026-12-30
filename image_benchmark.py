from pathlib import Path
from time import perf_counter
from tempfile import TemporaryDirectory
from benchmark import ExecutionMethod
from image_task_factory import create_image_tasks
from task_schedule import TaskScheduler
from fifo_strategy import FifoStrategy
from worker import Worker
from task_status import TaskStatus
from statistics import median
from image_task_factory import find_image_sources
from benchmark_result import BenchmarkResult
from benchmark_storage import save_benchmark_results
from resource_limits import detect_resource_limits


def benchmark_images(
        sources: list[Path],
        num_workers: int,
        execution_method: ExecutionMethod
) -> float:
    if not sources:
        raise ValueError("No images found")

    with TemporaryDirectory() as temp_dir:
        tasks = create_image_tasks(sources, Path(temp_dir))

        scheduler = TaskScheduler(FifoStrategy(), Worker())

        for task in tasks:
            scheduler.add_task(task)

        start = perf_counter()

        executed = execution_method(scheduler, num_workers)

        duration = perf_counter() - start

        if len(executed) != len(tasks) or not all(
                task.status == TaskStatus.COMPLETED
                for task in executed
        ):
            raise RuntimeError("Image processing failed")

        return duration


def benchmark_images_median(
        sources: list[Path],
        num_workers: int,
        execution_method: ExecutionMethod,
        repeats: int = 5
) -> float:
    if repeats <= 0:
        raise ValueError("Repeats must be positive")

    durations: list[float] = []

    for i in range(repeats):
        duration = benchmark_images(
            sources,
            num_workers,
            execution_method
        )

        durations.append(duration)

    return median(durations)


if __name__ == "__main__":
    sources = find_image_sources(Path("image_data/input"))
    limits = detect_resource_limits()

    methods = {
        "Threads": TaskScheduler.run_concurrent,
        "Processes": TaskScheduler.run_parallel
    }

    results: list[BenchmarkResult] = []

    print("Number of images: " + str(len(sources)))

    baseline = benchmark_images_median(
        sources, 1, TaskScheduler.run_concurrent
    )

    for method_name, method in methods.items():

        print("\n" + method_name)

        max_workers = (
            limits.max_threads if method_name == "Threads"
            else limits.max_processes
        )

        for workers in sorted({1, 2, 4, 8, max_workers}):

            if workers > len(sources):
                continue

            if not limits.allows(method_name, workers):
                continue

            if method_name == "Threads" and workers == 1:
                duration = baseline
            else:
                duration = benchmark_images_median(
                    sources, workers, method
                )

            result = BenchmarkResult(
                "resize-webp-800",
                len(sources),
                method_name,
                workers,
                baseline,
                duration
            )

            results.append(result)

            print("Workers: " + str(workers)
                  + " | Time: " + str(result.duration)
                  + " | SpeedUp: " + str(result.speedup)
                  + " | Efficiency: " + str(result.efficiency)
                  + " | Throughput: " + str(result.throughput))

    save_benchmark_results(
        results, "image_benchmark_results.json"
    )
