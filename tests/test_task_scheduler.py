from task_schedule import TaskScheduler
from fifo_strategy import FifoStrategy
from task_status import TaskStatus
from task import Task
import pytest
from exceptions import DuplicateTaskError, InvalidTaskStateError

def test_run_next_success() -> None:
    executed = []

    def my_function():
        executed.append("A")

    task = Task("A", 5, 1, my_function)

    scheduler = TaskScheduler(FifoStrategy())
    scheduler.add_task(task)

    result = scheduler.run_next()

    assert result is task
    assert task.status == TaskStatus.COMPLETED
    assert executed == ["A"]


def test_run_next_failure() -> None:
    def failing_function():
        raise ValueError("Something went wrong")

    task = Task("A", 5, 1, failing_function)

    scheduler = TaskScheduler(FifoStrategy())
    scheduler.add_task(task)

    result = scheduler.run_next()

    assert result is task
    assert task.status == TaskStatus.FAILED


def test_run_next_empty() -> None:
    scheduler = TaskScheduler(FifoStrategy())

    assert scheduler.run_next() is None

def test_duplicate_task_id() -> None:
    scheduler = TaskScheduler(FifoStrategy())

    task1 = Task("A", 5, 1, lambda: None)
    task2 = Task("A", 10, 3, lambda: None)

    scheduler.add_task(task1)

    with pytest.raises(DuplicateTaskError):
        scheduler.add_task(task2)

    assert scheduler.run_next() is task1
    assert scheduler.run_next() is None

def test_add_non_pending_task() -> None:
    scheduler = TaskScheduler(FifoStrategy())

    task = Task("A", 5, 1, lambda: None)
    task.start()

    with pytest.raises(InvalidTaskStateError):
        scheduler.add_task(task)

    assert scheduler.run_next() is None