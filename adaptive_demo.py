from benchmark_storage import load_benchmark_results
from adaptive_executor import run_adaptive
from task_schedule import TaskScheduler
from fifo_strategy import FifoStrategy
from worker import Worker
from task import Task
from benchmark import cpu_work, io_work
from time import perf_counter
from task_status import TaskStatus
from adaptive_executor import run_calibrated_adaptive
from benchmark_storage import save_benchmark_results
if __name__ == "__main__":

    results = load_benchmark_results("benchmark_results.json")
    scheduler = TaskScheduler(FifoStrategy(), Worker())

    num_tasks = 50
    for i in range(num_tasks):
        scheduler.add_task(Task(str(i), 0.2, 1, cpu_work))
    start = perf_counter()
    selected, executed, new_results = run_calibrated_adaptive(scheduler,
                                                              results, "CPU-bound", cpu_work, repeats=5)
    if new_results:
        save_benchmark_results(
            results + new_results,
            "benchmark_results.json"
        )
    duration = perf_counter() - start
    print("Method: " + selected.execution_method)
    print("Workers: " + str(selected.num_workers))
    print("Total time: " + str(duration))
    print("Executed tasks: " + str(len(executed)))
    completed = sum(task.status == TaskStatus.COMPLETED for task in executed)
    print("Completed tasks: " + str(completed))
    print("Requested tasks: " + str(num_tasks))
    if selected.benchmark_result is not None:
        print("Benchmark tasks: " + str(selected.benchmark_result.num_tasks))
    print("Match: " + selected.match.value)
    print("New benchmark results: " + str(len(new_results)))
