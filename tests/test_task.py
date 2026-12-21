from task import Task
from task_status import TaskStatus
import pytest
from exceptions import InvalidTaskStateError
from fifo_strategy import FifoStrategy
from priority_strategy import PriorityStrategy
from sjf_strategy import SJFStrategy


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


@pytest.fixture
def sample_tasks() -> list[Task]:
    return [
        Task("A", 10, 5, lambda: None),
        Task("B", 3, 2, lambda: None),
        Task("C", 3, 4, lambda: None)
    ]


def test_fifo(sample_tasks):
    strategy = FifoStrategy()

    selected = strategy.select_task(sample_tasks)

    assert selected.task_id == "A"


def test_priority(sample_tasks):
    strategy = PriorityStrategy()

    selected = strategy.select_task(sample_tasks)

    assert selected.task_id == "A"


def test_sjf(sample_tasks):
    strategy = SJFStrategy()

    selected = strategy.select_task(sample_tasks)

    assert selected.task_id == "C"


@pytest.mark.parametrize(
    "strategy",
    [FifoStrategy(), PriorityStrategy(), SJFStrategy()]
)
def test_empty_tasks(strategy):
    assert strategy.select_task([]) is None


@pytest.mark.parametrize(
    "strategy",
    [FifoStrategy(), PriorityStrategy(), SJFStrategy()]
)
def test_one_task(strategy):
    task = Task("task1", 10, 3, lambda: None)
    assert strategy.select_task([task]) == task


@pytest.mark.parametrize(
    "strategy",
    [FifoStrategy(), PriorityStrategy(), SJFStrategy()]
)
def test_same_tasks(strategy, sample_tasks):
    tasks = sample_tasks.copy()
    strategy.select_task(sample_tasks)
    assert tasks == sample_tasks

@pytest.mark.parametrize(
    "priority_a, duration_a, priority_b, duration_b",
    [
        (1, 1, 3, 10),
        (3, 10, 3, 2)
    ]
)
def test_priority_selection(
    priority_a, duration_a, priority_b, duration_b
) -> None:
    task1 = Task("A", duration_a, priority_a, lambda: None)
    task2 = Task("B", duration_b, priority_b, lambda: None)

    strategy = PriorityStrategy()

    assert strategy.select_task([task1, task2]) is task2


@pytest.mark.parametrize(
    "strategy",
    [PriorityStrategy(), SJFStrategy()]
)
def test_equal_tasks(strategy) -> None:
    task1 = Task("A", 10, 3, lambda: None)
    task2 = Task("B", 10, 3, lambda: None)

    assert strategy.select_task([task1, task2]) is task1

def test_actual_duration(monkeypatch) -> None:
    times = iter([100.0, 105.0])
    monkeypatch.setattr(
        "task.perf_counter",
        lambda: next(times)
    )
    task = Task("A", 10, 1, lambda: None)
    assert task.actual_duration is None
    task.start()
    task.complete()
    assert task.actual_duration == 5.0

def test_failed_task_duration(monkeypatch) -> None:
    times = iter([100.0, 103.0])
    monkeypatch.setattr("task.perf_counter", lambda: next(times))

    task = Task("A", 10, 1, lambda: None)

    task.start()
    task.fail()

    assert task.actual_duration == 3.0
    assert task.status == TaskStatus.FAILED