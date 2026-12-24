import pytest

from adaptive_executor import run_adaptive
from benchmark_result import BenchmarkResult
from task_schedule import TaskScheduler
from fifo_strategy import FifoStrategy
from task import Task
from task_status import TaskStatus
from worker import Worker


def adaptive_work() -> None:
    pass


@pytest.mark.parametrize("method", ["Threads", "Processes"])
def test_run_adaptive(method: str) -> None:

    scheduler = TaskScheduler(FifoStrategy(), Worker())

    for i in range(4):
        scheduler.add_task(Task(str(i), 1, 1, adaptive_work))

    result = BenchmarkResult(
        "CPU-bound", 4, method, 2, 4.0, 2.0
    )

    selected, executed = run_adaptive(
        scheduler, [result], "CPU-bound"
    )

    assert selected == result
    assert len(executed) == 4
    assert scheduler.pending_count == 0

    assert all(
        task.status == TaskStatus.COMPLETED
        for task in executed
    )

def test_adaptive_empty_scheduler() -> None:

    scheduler = TaskScheduler(FifoStrategy(), Worker())

    with pytest.raises(ValueError, match="No pending tasks"):
        run_adaptive(scheduler, [], "CPU-bound")

def test_adaptive_missing_profile() -> None:

    scheduler = TaskScheduler(FifoStrategy(), Worker())

    task = Task("A", 1, 1, adaptive_work)
    scheduler.add_task(task)

    with pytest.raises(ValueError, match="No matching benchmark results"):
        run_adaptive(scheduler, [], "CPU-bound")

    assert task.status == TaskStatus.PENDING
    assert scheduler.pending_count == 1

def test_adaptive_invalid_method() -> None:

    scheduler = TaskScheduler(FifoStrategy(), Worker())

    scheduler.add_task(Task("A", 1, 1, adaptive_work))

    result = BenchmarkResult(
        "CPU-bound", 1, "Unknown", 1, 1.0, 1.0
    )

    with pytest.raises(ValueError, match="Unknown execution method"):
        run_adaptive(scheduler, [result], "CPU-bound")

    assert scheduler.pending_count == 1