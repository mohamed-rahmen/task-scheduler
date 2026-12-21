from worker import Worker
from task import Task
from task_status import TaskStatus
import pytest
from exceptions import InvalidTaskStateError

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