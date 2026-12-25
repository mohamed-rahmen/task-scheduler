from time import perf_counter
from benchmark import cpu_work, io_work
from benchmark_storage import load_benchmark_results
from task import Task
from task_status import TaskStatus
from workload_type import WorkloadType
from fifo_strategy import FifoStrategy
from worker import Worker
from mixed_executor import run_mixed_concurrent


def create_mixed_tasks(num_tasks: int) -> list[Task]:
    tasks: list[Task] = []
    for i in range(num_tasks):
        tasks.append(
            Task("CPU-" + str(i), 0.2, 1, cpu_work,
                 WorkloadType.CPU_BOUND)
        )
        tasks.append(
            Task("IO-" + str(i), 0.2, 1, io_work,
                 WorkloadType.IO_BOUND)
        )
    return tasks


if __name__ == "__main__":
    results = load_benchmark_results("benchmark_results.json")
    tasks = create_mixed_tasks(16)
    start = perf_counter()
    plans, executed = run_mixed_concurrent(
        tasks, results, FifoStrategy, Worker
    )
    duration = perf_counter() - start
    for workload_type, plan in plans.items():
        print("Workload: " + workload_type.value
              + " | Method: " + plan.execution_method
              + " | Workers: " + str(plan.num_workers))
    print("Total time: " + str(duration))
    print("Executed tasks: " + str(len(executed)))
    print("Completed tasks: " + str(
        sum(task.status == TaskStatus.COMPLETED for task in executed)
    ))
