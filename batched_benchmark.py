from time import perf_counter
from statistics import median

from task import Task
from task_status import TaskStatus
from benchmark import cpu_work
from benchmark_result import BenchmarkResult
from benchmark_storage import load_benchmark_results
from batched_executor import run_batched_adaptive
from fifo_strategy import FifoStrategy
from worker import Worker
from resource_limits import ResourceLimits, detect_resource_limits


def run_once(
        results: list[BenchmarkResult],
        limits: ResourceLimits,
        enable_feedback: bool
) -> float:
    tasks = [
        Task(str(i), 1, 1, cpu_work)
        for i in range(48)
    ]

    start = perf_counter()

    reports, executed = run_batched_adaptive(
        tasks, results, "CPU-bound",
        FifoStrategy, Worker,
        batch_size=16,
        limits=limits,
        enable_feedback=enable_feedback
    )

    duration = perf_counter() - start

    if len(executed) != 48 or not all(
            task.status == TaskStatus.COMPLETED
            for task in executed
    ):
        raise RuntimeError("Execution failed")
    print("Feedback: " + str(enable_feedback)
          + " | Time: " + str(duration)
          + " | Plans: " + str([
        (report.plan.execution_method, report.plan.num_workers)
        for report in reports
    ]))
    return duration


if __name__ == "__main__":
    results = load_benchmark_results("benchmark_results.json")
    limits = detect_resource_limits()

    with_feedback = []
    without_feedback = []

    for i in range(5):
        if i % 2 == 0:
            without_feedback.append(run_once(results, limits, False))
            with_feedback.append(run_once(results, limits, True))
        else:
            with_feedback.append(run_once(results, limits, True))
            without_feedback.append(run_once(results, limits, False))

    adaptive_time = median(with_feedback)
    fixed_time = median(without_feedback)

    speedup = fixed_time / adaptive_time
    improvement = (1 - adaptive_time / fixed_time) * 100

    print("Without feedback: " + str(fixed_time))
    print("With feedback: " + str(adaptive_time))
    print("SpeedUp: " + str(speedup))
    print("Improvement: " + str(improvement) + "%")
