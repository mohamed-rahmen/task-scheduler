from pathlib import Path
from time import perf_counter
from tempfile import TemporaryDirectory

from duration_estimator import DurationEstimator
from duration_service import apply_duration_estimates
from image_task_factory import create_image_tasks
from scheduling_strategy import SchedulingStrategy
from task_schedule import TaskScheduler
from task_status import TaskStatus
from timed_worker import TimedWorker
from statistics import median

from image_task_factory import find_image_sources
from duration_storage import load_duration_history
from fifo_strategy import FifoStrategy
from sjf_strategy import SJFStrategy


def benchmark_strategy(
        sources: list[Path],
        strategy: SchedulingStrategy,
        estimator: DurationEstimator,
        num_workers: int = 4
) -> tuple[float, float, float]:
    with TemporaryDirectory() as temp_dir:

        tasks = create_image_tasks(sources, Path(temp_dir))

        apply_duration_estimates(tasks, estimator)

        worker = TimedWorker()

        scheduler = TaskScheduler(strategy, worker)

        for task in tasks:
            scheduler.add_task(task)

        worker.begin_measurement()

        start = perf_counter()

        executed = scheduler.run_concurrent(num_workers)

        duration = perf_counter() - start

        if len(executed) != len(tasks) or not all(
                task.status == TaskStatus.COMPLETED
                for task in executed
        ):
            raise RuntimeError("Execution failed")

        return (
            duration,
            worker.average_waiting_time,
            worker.average_completion_time
        )


if __name__ == "__main__":
    sources = find_image_sources(Path("image_data/input"))

    estimator = load_duration_history("duration_history.json")

    strategies = [
        ("FIFO", FifoStrategy),
        ("SJF", SJFStrategy)
    ]

    results = {
        "FIFO": [],
        "SJF": []
    }

    for i in range(5):

        order = strategies if i % 2 == 0 else strategies[::-1]

        for name, strategy in order:
            result = benchmark_strategy(
                sources, strategy(), estimator, 4
            )

            results[name].append(result)

    for name, measurements in results.items():
        duration = median([m[0] for m in measurements])
        waiting = median([m[1] for m in measurements])
        completion = median([m[2] for m in measurements])

        print("\nStrategy: " + name)
        print("Total time: " + str(duration))
        print("Average waiting time: " + str(waiting))
        print("Average completion time: " + str(completion))
