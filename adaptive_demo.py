from benchmark_storage import load_benchmark_results
from adaptive_executor import run_adaptive
from task_schedule import TaskScheduler
from fifo_strategy import FifoStrategy
from worker import Worker
from task import Task
from benchmark import cpu_work, io_work
from time import perf_counter
from task_status import TaskStatus

if __name__ == "__main__":

    results = load_benchmark_results("benchmark_results.json")

    scheduler = TaskScheduler(FifoStrategy(), Worker())

    for i in range(32):
        scheduler.add_task(Task(str(i), 0.2, 1, cpu_work))
    start = perf_counter()

    selected, executed = run_adaptive(
        scheduler, results, "CPU-bound"
    )

    duration = perf_counter() - start

    print("Method: " + selected.execution_method)
    print("Workers: " + str(selected.num_workers))
    print("Actual time: " + str(duration))
    print("Executed tasks: " + str(len(executed)))
    completed = sum(
        task.status == TaskStatus.COMPLETED
        for task in executed
    )

    print("Completed tasks: " + str(completed))