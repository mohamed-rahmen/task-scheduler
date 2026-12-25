from time import perf_counter
from statistics import median
from mixed_demo import create_mixed_tasks
from benchmark_result import BenchmarkResult
from benchmark_storage import load_benchmark_results
from mixed_executor import run_mixed_adaptive, run_mixed_concurrent
from fifo_strategy import FifoStrategy
from worker import Worker
from task_status import TaskStatus


def benchmark_mixed(
        results: list[BenchmarkResult],
        num_tasks: int,
        concurrent: bool
) -> float:
    tasks = create_mixed_tasks(num_tasks)

    start = perf_counter()

    if concurrent:
        plans, executed = run_mixed_concurrent(
            tasks, results, FifoStrategy, Worker
        )
    else:
        plans, executed = run_mixed_adaptive(
            tasks, results, FifoStrategy(), Worker()
        )

    duration = perf_counter() - start

    if len(executed) != len(tasks):
        raise RuntimeError("Missing tasks")

    if any(task.status != TaskStatus.COMPLETED for task in executed):
        raise RuntimeError("Benchmark contains failed tasks")

    return duration


if __name__ == "__main__":

    results = load_benchmark_results("benchmark_results.json")
    sequential_times = []
    concurrent_times = []
    for _ in range(5):
        sequential_times.append(
            benchmark_mixed(results, 16, False)
        )
        concurrent_times.append(
            benchmark_mixed(results, 16, True)
        )
    sequential_time = median(sequential_times)
    concurrent_time = median(concurrent_times)
    speedup = sequential_time / concurrent_time
    improvement = (
                          (sequential_time - concurrent_time) / sequential_time
                  ) * 100
    print("Sequential time: " + str(sequential_time))
    print("Concurrent time: " + str(concurrent_time))
    print("SpeedUp: " + str(speedup))
    print("Improvement: " + str(improvement) + "%")
