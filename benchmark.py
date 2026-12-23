from time import sleep, perf_counter
from task import Task
from worker import Worker
from task_schedule import TaskScheduler
from fifo_strategy import FifoStrategy
from statistics import median
from task_status import TaskStatus
from collections.abc import Callable

def io_work() -> None:
    sleep(0.2)


def cpu_work() -> None:
    total = 0

    for i in range(2000000):
        total += i * i


def benchmark(num_workers: int,function: Callable[[], None]) -> float:
    scheduler = TaskScheduler(FifoStrategy(), Worker())
    for i in range(16):
        task = Task(str(i), 0.2, 1, function)
        scheduler.add_task(task)
    start = perf_counter()
    results = scheduler.run_concurrent(num_workers)
    duration = perf_counter() - start
    if len(results) != 16:
        raise RuntimeError("Missing tasks")
    if any(task.status != TaskStatus.COMPLETED for task in results):
        raise RuntimeError("Benchmark contains failed tasks")
    return duration


def benchmark_median(num_workers: int,function:Callable[[],None], repeats: int = 5) -> float:
    durations = []

    for _ in range(repeats):
        durations.append(benchmark(num_workers,function))

    return median(durations)


if __name__ == "__main__":
    for workers in [1, 2, 4, 8]:
        duration = benchmark_median(workers,cpu_work)
        if workers == 1:
            baseline = duration
        speedup = baseline / duration
        efficiency = (speedup / workers) * 100
        throughput = 16 / duration
        print("Workers: " + str(workers) + " | " + "Time: " + str(duration) + " | " + "SpeedUp: " + str(speedup)
              + " | " + "Efficiency: " + str(efficiency) + " | " + "Throughput: " + str(throughput))
