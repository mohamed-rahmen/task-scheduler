from task import Task
from task_status import TaskStatus
import pytest
from exceptions import InvalidTaskStateError

def test_initial_status() -> None:
    task = Task("task1", 10, 3, lambda: None)

    assert task.status == TaskStatus.PENDING


def test_start_status() -> None:
    task = Task("task1", 10, 3, lambda: None)
    task.start()
    assert task.status == TaskStatus.RUNNING


def test_complete_status() -> None:
    task = Task("task1", 10, 3, lambda: None)
    task.start()
    task.complete()
    assert task.status == TaskStatus.COMPLETED


def test_start_fail_status() -> None:
    task = Task("task1", 10, 3, lambda: None)
    with pytest.raises(InvalidTaskStateError):
        task.fail()
    assert task.status == TaskStatus.PENDING



def test_running_fail_status() -> None:
    task = Task("task1", 10, 3, lambda: None)
    task.start()
    task.fail()
    assert task.status == TaskStatus.FAILED


def test_start_twice_status() -> None:
    task = Task("task1", 10, 3, lambda: None)
    with pytest.raises(InvalidTaskStateError):
        task.start()
        task.start()
    assert task.status == TaskStatus.RUNNING

def test_complete_pending_status() -> None:
    task = Task("task1", 10, 3, lambda: None)
    with pytest.raises(InvalidTaskStateError):
        task.complete()
    assert task.status == TaskStatus.PENDING