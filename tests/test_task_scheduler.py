from task_schedule import TaskScheduler
from fifo_strategy import FifoStrategy
from priority_strategy import PriorityStrategy
from sjf_strategy import SJFStrategy
from task_status import TaskStatus
from task import Task
import pytest
from exceptions import DuplicateTaskError, InvalidTaskStateError
from worker import Worker
from threading import Lock
from threading import Barrier
from multiprocessing import get_context
from functools import partial
import os
from concurrent.futures.process import BrokenProcessPool
from concurrent.futures import ProcessPoolExecutor


def test_run_next_success() -> None:
    executed = []

    def my_function():
        executed.append("A")

    task = Task("A", 5, 1, my_function)

    scheduler = TaskScheduler(FifoStrategy(), Worker())
    scheduler.add_task(task)

    result = scheduler.run_next()

    assert result is task
    assert task.status == TaskStatus.COMPLETED
    assert executed == ["A"]


def test_run_next_failure() -> None:
    def failing_function():
        raise ValueError("Something went wrong")

    task = Task("A", 5, 1, failing_function)

    scheduler = TaskScheduler(FifoStrategy(), Worker())
    scheduler.add_task(task)

    result = scheduler.run_next()

    assert result is task
    assert task.status == TaskStatus.FAILED


def test_run_next_empty() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())

    assert scheduler.run_next() is None


def test_duplicate_task_id() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())

    task1 = Task("A", 5, 1, lambda: None)
    task2 = Task("A", 10, 3, lambda: None)

    scheduler.add_task(task1)

    with pytest.raises(DuplicateTaskError):
        scheduler.add_task(task2)

    assert scheduler.run_next() is task1
    assert scheduler.run_next() is None


def test_add_non_pending_task() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())

    task = Task("A", 5, 1, lambda: None)
    task.start()

    with pytest.raises(InvalidTaskStateError):
        scheduler.add_task(task)

    assert scheduler.run_next() is None


@pytest.mark.parametrize(
    "strategy, expected_order",
    [
        (FifoStrategy(), ["A", "B", "C"]),
        (PriorityStrategy(), ["B", "C", "A"]),
        (SJFStrategy(), ["C", "A", "B"]),
    ]
)
def test_execution_order(strategy, expected_order):
    executed = []
    scheduler = TaskScheduler(strategy, Worker())

    scheduler.add_task(Task("A", 5, 1, lambda: executed.append("A")))
    scheduler.add_task(Task("B", 10, 3, lambda: executed.append("B")))
    scheduler.add_task(Task("C", 2, 2, lambda: executed.append("C")))

    for _ in range(3):
        scheduler.run_next()

    assert executed == expected_order
    assert scheduler.run_next() is None


def test_run_all_mixed_results() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())

    def failing_function():
        raise ValueError("Task failed")

    task1 = Task("A", 5, 1, lambda: None)
    task2 = Task("B", 5, 1, failing_function)
    task3 = Task("C", 5, 1, lambda: None)

    scheduler.add_task(task1)
    scheduler.add_task(task2)
    scheduler.add_task(task3)

    results = scheduler.run_all()

    assert results == [task1, task2, task3]

    assert task1.status == TaskStatus.COMPLETED
    assert task2.status == TaskStatus.FAILED
    assert task3.status == TaskStatus.COMPLETED

    assert scheduler.run_next() is None


def test_run_all_empty() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())

    assert scheduler.run_all() == []


def test_concurrent_execution() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())
    executed = []
    lock = Lock()

    def record(task_id):
        with lock:
            executed.append(task_id)

    for i in range(100):
        task = Task(str(i), 1, 1, lambda i=i: record(i))
        scheduler.add_task(task)

    results = scheduler.run_concurrent(4)

    assert len(results) == 100
    assert sorted(executed) == list(range(100))
    assert all(task.status == TaskStatus.COMPLETED for task in results)


def test_tasks_run_concurrently() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())
    barrier = Barrier(2)

    def work() -> None:
        barrier.wait(timeout=5)

    task1 = Task("A", 1, 1, work)
    task2 = Task("B", 1, 1, work)

    scheduler.add_task(task1)
    scheduler.add_task(task2)

    results = scheduler.run_concurrent(2)

    assert len(results) == 2
    assert task1.status == TaskStatus.COMPLETED
    assert task2.status == TaskStatus.COMPLETED


def test_concurrent_empty() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())

    assert scheduler.run_concurrent(4) == []


@pytest.mark.parametrize("num_workers", [0, -1])
def test_invalid_worker_count(num_workers: int) -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())

    with pytest.raises(ValueError):
        scheduler.run_concurrent(num_workers)


def test_concurrent_mixed_results() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())

    def failing_function() -> None:
        raise ValueError("Task failed")

    task1 = Task("A", 1, 1, lambda: None)
    task2 = Task("B", 1, 1, failing_function)
    task3 = Task("C", 1, 1, lambda: None)

    scheduler.add_task(task1)
    scheduler.add_task(task2)
    scheduler.add_task(task3)

    results = scheduler.run_concurrent(2)

    assert len(results) == 3
    assert task1.status == TaskStatus.COMPLETED
    assert task2.status == TaskStatus.FAILED
    assert task3.status == TaskStatus.COMPLETED
    assert scheduler.run_next() is None


def parallel_work() -> None:
    pass


def test_parallel_execution() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())
    tasks = []

    for i in range(6):
        task = Task(str(i), 1, 1, parallel_work)
        tasks.append(task)
        scheduler.add_task(task)

    results = scheduler.run_parallel(2)

    assert len(results) == 6
    assert sorted(t.task_id for t in results) == [
        "0", "1", "2", "3", "4", "5"
    ]

    for task in tasks:
        assert task.status == TaskStatus.COMPLETED
        assert task.actual_duration is not None

    assert scheduler.run_next() is None


def parallel_failing_work() -> None:
    raise ValueError("Task failed")


def test_parallel_mixed_results() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())

    task1 = Task("A", 1, 1, parallel_work)
    task2 = Task("B", 1, 1, parallel_failing_work)
    task3 = Task("C", 1, 1, parallel_work)

    scheduler.add_task(task1)
    scheduler.add_task(task2)
    scheduler.add_task(task3)

    results = scheduler.run_parallel(2)

    assert len(results) == 3
    assert task1.status == TaskStatus.COMPLETED
    assert task2.status == TaskStatus.FAILED
    assert task3.status == TaskStatus.COMPLETED

    assert all(t.actual_duration is not None for t in results)
    assert scheduler.run_next() is None


def wait_at_barrier(barrier) -> None:
    barrier.wait(timeout=10)


def test_parallel_barrier() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())

    with get_context("spawn").Manager() as manager:
        barrier = manager.Barrier(2)

        work = partial(wait_at_barrier, barrier)

        task1 = Task("A", 1, 1, work)
        task2 = Task("B", 1, 1, work)

        scheduler.add_task(task1)
        scheduler.add_task(task2)

        results = scheduler.run_parallel(2)

        assert len(results) == 2
        assert task1.status == TaskStatus.COMPLETED
        assert task2.status == TaskStatus.COMPLETED


def test_parallel_serialization_failure() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())
    task1 = Task("A", 5, 1, lambda: None)
    task2 = Task("B", 5, 1, parallel_work)
    scheduler.add_task(task1)
    scheduler.add_task(task2)
    results = scheduler.run_parallel(1)
    assert len(results) == 2
    assert task1.status == TaskStatus.FAILED
    assert task1.actual_duration is None
    assert task2.status == TaskStatus.COMPLETED


def crash_process() -> None:
    os._exit(1)


def test_broken_process_pool() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())

    task1 = Task("A", 5, 1, crash_process)
    task2 = Task("B", 5, 1, parallel_work)

    scheduler.add_task(task1)
    scheduler.add_task(task2)

    with pytest.raises(BrokenProcessPool):
        scheduler.run_parallel(1)

    assert task1.status == TaskStatus.FAILED
    assert task1.actual_duration is None
    assert task2.status == TaskStatus.PENDING


def test_parallel_submit_failure(monkeypatch) -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())

    task = Task("A", 5, 1, parallel_work)
    scheduler.add_task(task)

    def broken_submit(*args, **kwargs):
        raise BrokenProcessPool("Submission failed")

    monkeypatch.setattr(
        ProcessPoolExecutor,
        "submit",
        broken_submit
    )

    with pytest.raises(BrokenProcessPool):
        scheduler.run_parallel(1)

    assert task.status == TaskStatus.FAILED
    assert task.actual_duration is None


def test_pending_count() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())
    assert scheduler.pending_count == 0
    scheduler.add_task(Task("A", 5, 1, lambda: None))
    scheduler.add_task(Task("B", 5, 1, lambda: None))
    assert scheduler.pending_count == 2
    scheduler.run_next()
    assert scheduler.pending_count == 1

    scheduler.run_all()

    assert scheduler.pending_count == 0
