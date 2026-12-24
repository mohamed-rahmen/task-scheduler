from task_schedule import TaskScheduler
from task import Task
from benchmark_result import BenchmarkResult
from adaptive_selector import select_balanced


def run_adaptive(scheduler: TaskScheduler, results: list[BenchmarkResult], workload: str, tolerance: float = 0.05
                 ) -> tuple[BenchmarkResult, list[Task]]:
    num_tasks = scheduler.pending_count
    if num_tasks == 0:
        raise ValueError("No pending tasks")
    selected = select_balanced(
        results, workload, num_tasks, tolerance
    )
    if selected.execution_method == "Threads":
        executed = scheduler.run_concurrent(selected.num_workers)
    elif selected.execution_method == "Processes":
        executed = scheduler.run_parallel(selected.num_workers)
    else:
        raise ValueError("Unknown execution method")
    return selected, executed
