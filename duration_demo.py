from benchmark import io_work
from task import Task
from task_schedule import TaskScheduler
from fifo_strategy import FifoStrategy
from worker import Worker
from duration_service import (
    apply_duration_estimates,
    record_execution_durations
)
from duration_storage import (
    load_duration_history,
    save_duration_history
)

if __name__ == "__main__":

    file_path = "duration_history.json"

    estimator = load_duration_history(file_path)

    tasks = [
        Task("A", 5.0, 1, io_work, operation_key="io_sleep"),
        Task("B", 5.0, 1, io_work, operation_key="io_sleep"),
        Task("C", 5.0, 1, io_work, operation_key="io_sleep")
    ]

    apply_duration_estimates(tasks, estimator)
    scheduler = TaskScheduler(FifoStrategy(), Worker())
    for task in tasks:
        scheduler.add_task(task)
    executed = scheduler.run_all()
    record_execution_durations(executed, estimator)
    save_duration_history(estimator, file_path)
    for task in executed:
        print("Task: " + task.task_id
              + " | Estimated: " + str(task.estimated_duration)
              + " | Actual: " + str(task.actual_duration))

    print("Next estimate: " + str(
        estimator.estimate("io_sleep", 5.0)
    ))

