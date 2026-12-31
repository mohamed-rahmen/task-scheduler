from worker import Worker
from task import Task
from task_status import TaskStatus
import pytest
from exceptions import InvalidTaskStateError
from worker import execute_task
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context


def test_worker_success() -> None:
    executed = []
    task = Task("A", 5, 1, lambda: executed.append("A"))
    worker = Worker()
    worker.execute(task)
    assert executed == ["A"]
    assert task.status == TaskStatus.COMPLETED
    assert task.actual_duration is not None


def test_worker_fail() -> None:
    executed = []

    def failing_function():
        executed.append("A")
        raise ValueError("Something went wrong")

    task = Task("A", 5, 1, failing_function)
    worker = Worker()
    worker.execute(task)
    assert executed == ["A"]
    assert task.status == TaskStatus.FAILED
    assert task.actual_duration is not None


def test_worker_cannot_execute_completed_task() -> None:
    executed = []
    task = Task("A", 5, 1, lambda: executed.append("A"))
    worker = Worker()
    worker.execute(task)
    with pytest.raises(InvalidTaskStateError):
        worker.execute(task)

    assert task.status == TaskStatus.COMPLETED
    assert executed == ["A"]


def test_execute_task_result() -> None:
    task = Task("A", 5, 1, lambda: None)

    result = execute_task(task)

    assert result.task_id == "A"
    assert result.status == TaskStatus.COMPLETED
    assert result.actual_duration == task.actual_duration
    assert result.actual_duration is not None


def test_execute_task_failed_result() -> None:
    def failing_function() -> None:
        raise ValueError("Task failed")

    task = Task("A", 5, 1, failing_function)

    result = execute_task(task)

    assert result.task_id == "A"
    assert result.status == TaskStatus.FAILED
    assert result.actual_duration is not None
    assert result.actual_duration == task.actual_duration


def do_nothing() -> None:
    pass


def test_execute_task_in_process() -> None:
    task = Task("A", 5, 1, do_nothing)

    with ProcessPoolExecutor(
            max_workers=1,
            mp_context=get_context("spawn")
    ) as executor:
        future = executor.submit(execute_task, task)
        result = future.result(timeout=20)

    assert result.task_id == "A"
    assert result.status == TaskStatus.COMPLETED
    assert result.actual_duration >= 0

    assert task.status == TaskStatus.PENDING
    assert task.actual_duration is None
