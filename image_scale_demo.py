from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from image_task_factory import (
    find_image_sources,
    repeat_image_sources,
    create_image_tasks
)

from benchmark_storage import load_benchmark_results
from batched_executor import run_batched_adaptive
from fifo_strategy import FifoStrategy
from worker import Worker
from task_status import TaskStatus
from resource_limits import detect_resource_limits

if __name__ == "__main__":
    sources = find_image_sources(Path("image_data/input"))

    results = load_benchmark_results("image_benchmark_results.json")

    limits = detect_resource_limits()

    for num_images in [64, 128, 512]:

        repeated_sources = repeat_image_sources(
            sources, num_images
        )

        with TemporaryDirectory() as temp_dir:

            tasks = create_image_tasks(
                repeated_sources, Path(temp_dir)
            )

            start = perf_counter()

            reports, executed = run_batched_adaptive(
                tasks,
                results,
                "resize-webp-800",
                FifoStrategy,
                Worker,
                batch_size=32,
                limits=limits
            )

            duration = perf_counter() - start

            completed = sum(
                task.status == TaskStatus.COMPLETED
                for task in executed
            )

            print("\nImages: " + str(num_images))
            print("Completed: " + str(completed))
            print("Batches: " + str(len(reports)))
            print("Total time: " + str(duration))
            print("Throughput: " + str(completed / duration))

            for report in reports:
                print("Batch: " + str(report.batch_number)
                      + " | Method: " + report.plan.execution_method
                      + " | Workers: " + str(report.plan.num_workers))
