from task import Task
from duration_estimator import DurationEstimator
from duration_service import (
    apply_duration_estimates,
    record_execution_durations
)


def test_apply_duration_estimates() -> None:

    estimator = DurationEstimator()
    estimator.record("resize", 2.0)

    task = Task("A", 5, 1, lambda: None, operation_key="resize")

    apply_duration_estimates([task], estimator)

    assert task.estimated_duration == 2.0


def test_record_execution_duration() -> None:

    estimator = DurationEstimator()

    task = Task("A", 5, 1, lambda: None, operation_key="resize")

    task.start()
    task.complete()

    record_execution_durations([task], estimator)

    assert estimator.estimate("resize", 5.0) == task.actual_duration


def test_ignore_failed_tasks() -> None:

    estimator = DurationEstimator()

    task = Task("A", 5, 1, lambda: None, operation_key="resize")

    task.start()
    task.fail()

    record_execution_durations([task], estimator)

    assert estimator.estimate("resize", 5.0) == 5.0