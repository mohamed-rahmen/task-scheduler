from time import perf_counter
from benchmark import cpu_work, io_work
from benchmark_storage import load_benchmark_results
from task import Task
from task_status import TaskStatus
from workload_type import WorkloadType
from fifo_strategy import FifoStrategy
from worker import Worker
from mixed_executor import run_mixed_concurrent
from workload_classifier import WorkloadClassifier
from resource_limits import detect_resource_limits


def create_mixed_tasks(
        num_tasks: int,
        declare_workload: bool = True
) -> list[Task]:
    tasks: list[Task] = []
    cpu_type = (
        WorkloadType.CPU_BOUND if declare_workload
        else WorkloadType.UNKNOWN
    )
    io_type = (
        WorkloadType.IO_BOUND if declare_workload
        else WorkloadType.UNKNOWN
    )
    for i in range(num_tasks):
        tasks.append(
            Task("CPU-" + str(i), 0.2, 1, cpu_work, cpu_type)
        )
        tasks.append(
            Task("IO-" + str(i), 0.2, 1, io_work, io_type)
        )
    return tasks


if __name__ == "__main__":

    results = load_benchmark_results("benchmark_results.json")
    classifier = WorkloadClassifier()
    classifier.register(cpu_work, WorkloadType.CPU_BOUND)
    classifier.register(io_work, WorkloadType.IO_BOUND)
    tasks = create_mixed_tasks(16, declare_workload=False)
    start = perf_counter()
    limits = detect_resource_limits()
    plans, executed = run_mixed_concurrent(
        tasks, results, FifoStrategy, Worker,
        classifier=classifier, limits=limits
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
    print("Max processes: " + str(limits.max_processes))
    print("Max threads: " + str(limits.max_threads))
