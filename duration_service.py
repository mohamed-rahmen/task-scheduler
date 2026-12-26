from task import Task
from task_status import TaskStatus
from duration_estimator import DurationEstimator


def apply_duration_estimates(tasks: list[Task], estimator: DurationEstimator) -> None:
    for task in tasks:
        if task.operation_key is None:
            continue
        if task.status != TaskStatus.PENDING:
            continue
        task.estimated_duration = estimator.estimate(
            task.operation_key,
            task.estimated_duration
        )


def record_execution_durations(tasks: list[Task], estimator: DurationEstimator) -> None:
    for task in tasks:
        if task.operation_key is None:
            continue
        if task.status != TaskStatus.COMPLETED:
            continue
        if task.actual_duration is None:
            continue
        estimator.record(
            task.operation_key,
            task.actual_duration
        )
