from typing import Callable
from benchmark import benchmark_median
from benchmark_result import BenchmarkResult
from task_schedule import TaskScheduler
from resource_limits import ResourceLimits


def calibrate(workload: str, function: Callable[[], None], num_tasks: int, repeats: int = 5,
              limits: ResourceLimits | None = None
              ) -> list[BenchmarkResult]:
    if num_tasks <= 0:
        raise ValueError("Number of tasks must be positive")
    if repeats <= 0:
        raise ValueError("Number of repeats must be positive")
    results: list[BenchmarkResult] = []
    methods = {"Threads": TaskScheduler.run_concurrent, "Processes": TaskScheduler.run_parallel}
    baseline = benchmark_median(1, function, TaskScheduler.run_concurrent,
                                repeats=repeats, num_tasks=num_tasks)
    for method_name, method in methods.items():
        for workers in [1, 2, 4, 8]:
            if workers > num_tasks:
                continue
            if limits is not None and not limits.allows(method_name, workers):
                continue
            if method_name == "Threads" and workers == 1:
                duration = baseline
            else:
                duration = benchmark_median(workers, function, method, repeats=repeats, num_tasks=num_tasks)
            result = BenchmarkResult(workload, num_tasks, method_name, workers, baseline, duration)
            results.append(result)

    return results
