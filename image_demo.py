from pathlib import Path
from time import perf_counter
from tempfile import mkdtemp
from duration_service import (
    apply_duration_estimates,
    record_execution_durations
)

from duration_storage import (
    load_duration_history,
    save_duration_history
)
from image_task_factory import find_image_sources, create_image_tasks
from benchmark_storage import load_benchmark_results
from adaptive_executor import run_adaptive
from task_schedule import TaskScheduler
from fifo_strategy import FifoStrategy
from worker import Worker
from task_status import TaskStatus
from resource_limits import detect_resource_limits
from sjf_strategy import SJFStrategy

if __name__ == "__main__":
    sources = find_image_sources(Path("image_data/input"))
    results = load_benchmark_results("image_benchmark_results.json")
    limits = detect_resource_limits()

    output_root = Path("image_data/output")
    output_root.mkdir(parents=True, exist_ok=True)

    output_dir = Path(mkdtemp(prefix="run-", dir=output_root))

    tasks = create_image_tasks(sources, output_dir)
    file_path = "duration_history.json"

    estimator = load_duration_history(file_path)

    apply_duration_estimates(tasks, estimator)
    scheduler = TaskScheduler(SJFStrategy(), Worker())

    for task in tasks:
        scheduler.add_task(task)

    start = perf_counter()

    plan, executed = run_adaptive(
        scheduler,
        results,
        "resize-webp-800",
        limits=limits
    )

    duration = perf_counter() - start
    record_execution_durations(executed, estimator)

    save_duration_history(estimator, file_path)
    completed = sum(
        task.status == TaskStatus.COMPLETED
        for task in executed
    )

    print("Method: " + plan.execution_method)
    print("Workers: " + str(plan.num_workers))
    print("Actual time: " + str(duration))
    print("Completed images: " + str(completed))
    print("Output: " + str(output_dir))
    input_size = sum(
        path.stat().st_size for path in sources
    )

    output_size = sum(
        path.stat().st_size
        for path in output_dir.glob("*.webp")
    )

    if completed == len(sources) and input_size > 0:
        reduction = (1 - output_size / input_size) * 100

        print("Original size: " + str(input_size / 1000000) + " MB")
        print("Output size: " + str(output_size / 1000000) + " MB")
        print("Size reduction: " + str(reduction) + "%")

    operation_keys = {
        task.operation_key for task in tasks
        if task.operation_key is not None
    }

    for key in sorted(operation_keys):
        print("Operation: " + key
              + " | Next estimate: "
              + str(estimator.estimate(key, 1.0)))
