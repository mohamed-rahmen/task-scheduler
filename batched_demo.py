from time import perf_counter

from task import Task
from benchmark import cpu_work
from benchmark_storage import load_benchmark_results
from batched_executor import run_batched_adaptive
from fifo_strategy import FifoStrategy
from worker import Worker
from resource_limits import detect_resource_limits


if __name__ == "__main__":
    results = load_benchmark_results("benchmark_results.json")
    limits = detect_resource_limits()

    tasks = [
        Task(str(i), 1, 1, cpu_work)
        for i in range(48)
    ]

    start = perf_counter()

    reports, executed = run_batched_adaptive(
        tasks,
        results,
        "CPU-bound",
        FifoStrategy,
        Worker,
        batch_size=16,
        limits=limits
    )

    duration = perf_counter() - start

    for report in reports:
        print("\nBatch: " + str(report.batch_number))
        print("Method: " + report.plan.execution_method)
        print("Workers: " + str(report.plan.num_workers))

        if report.plan.benchmark_result is not None:
            print("Expected time: " +
                  str(report.plan.benchmark_result.duration))

        print("Actual time: " + str(report.duration))
        print("Completed: " + str(report.completed_tasks))

    print("\nTotal time: " + str(duration))
    print("Executed tasks: " + str(len(executed)))