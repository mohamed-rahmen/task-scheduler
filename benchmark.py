from time import sleep, perf_counter
from task import Task
from worker import Worker
from task_schedule import TaskScheduler
from fifo_strategy import FifoStrategy
from statistics import median
from task_status import TaskStatus
from collections.abc import Callable
from benchmark_result import BenchmarkResult
from benchmark_storage import save_benchmark_results


def io_work() -> None:
    sleep(0.2)


def cpu_work() -> None:
    total = 0

    for i in range(2000000):
        total += i * i


ExecutionMethod = Callable[[TaskScheduler, int], list[Task]]


def benchmark(num_workers: int, function: Callable[[], None],
              execution_method: ExecutionMethod = TaskScheduler.run_concurrent,
              num_tasks: int = 16
              ) -> float:
    if num_tasks <= 0:
        raise ValueError("Number of tasks must be positive")
    scheduler = TaskScheduler(FifoStrategy(), Worker())
    for i in range(num_tasks):
        task = Task(str(i), 0.2, 1, function)
        scheduler.add_task(task)
    start = perf_counter()
    results = execution_method(scheduler, num_workers)
    duration = perf_counter() - start
    if len(results) != num_tasks:
        raise RuntimeError("Missing tasks")
    if any(task.status != TaskStatus.COMPLETED for task in results):
        raise RuntimeError("Benchmark contains failed tasks")
    return duration


def benchmark_median(num_workers: int, function: Callable[[], None],
                     execution_method: ExecutionMethod = TaskScheduler.run_concurrent,
                     repeats: int = 5,
                     num_tasks: int = 16
                     ) -> float:
    durations = []
    for _ in range(repeats):
        durations.append(
            benchmark(num_workers, function, execution_method, num_tasks)
        )
    return median(durations)


if __name__ == "__main__":
    workloads = {
        "IO-bound": io_work,
        "CPU-bound": cpu_work
    }
    methods = {
        "Threads": TaskScheduler.run_concurrent,
        "Processes": TaskScheduler.run_parallel
    }
    benchmark_results: list[BenchmarkResult] = []
    for num_tasks in [4, 16, 32]:
        print("\nNumber of tasks: " + str(num_tasks))
        for workload_name, function in workloads.items():
            print("\n" + workload_name)
            baseline = benchmark_median(
                1, function, TaskScheduler.run_concurrent,
                num_tasks=num_tasks
            )
            for method_name, method in methods.items():
                print("\n" + method_name)
                for workers in [1, 2, 4, 8]:
                    if method_name == "Threads" and workers == 1:
                        duration = baseline
                    else:
                        duration = benchmark_median(
                            workers, function, method,
                            num_tasks=num_tasks
                        )
                    result = BenchmarkResult(workload_name, num_tasks, method_name, workers, baseline, duration)
                    benchmark_results.append(result)
                    print("Workers: " + str(result.num_workers) + " | "
                          + "Time: " + str(result.duration) + " | "
                          + "SpeedUp: " + str(result.speedup) + " | "
                          + "Efficiency: " + str(result.efficiency) + " | "
                          + "Throughput: " + str(result.throughput))
    save_benchmark_results(benchmark_results, "benchmark_results.json")
    print("Saved results: " + str(len(benchmark_results)))
