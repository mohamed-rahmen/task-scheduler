import pytest

from task import Task
from batched_executor import split_batches
from batched_executor import run_batched_adaptive
from benchmark_result import BenchmarkResult
from fifo_strategy import FifoStrategy
from worker import Worker
from task_status import TaskStatus
from exceptions import DuplicateTaskError, InvalidTaskStateError
import batched_executor


def test_split_batches() -> None:
    tasks = [
        Task(str(i), 1, 1, lambda: None)
        for i in range(10)
    ]

    batches = split_batches(tasks, 4)
    assert len(batches) == 3
    assert batches[0] == tasks[0:4]
    assert batches[1] == tasks[4:8]
    assert batches[2] == tasks[8:10]


def test_split_empty_tasks() -> None:
    assert split_batches([], 4) == []


def test_invalid_batch_size() -> None:
    with pytest.raises(ValueError):
        split_batches([], 0)


def test_run_batched_adaptive() -> None:
    tasks = [
        Task(str(i), 1, 1, lambda: None)
        for i in range(10)
    ]

    results = [
        BenchmarkResult("IO-bound", 4, "Threads", 4, 4.0, 1.0),
        BenchmarkResult("IO-bound", 2, "Threads", 2, 2.0, 1.0)
    ]

    reports, executed = run_batched_adaptive(
        tasks, results, "IO-bound",
        FifoStrategy, Worker, batch_size=4
    )

    assert len(reports) == 3
    assert len(executed) == 10

    assert [r.executed_tasks for r in reports] == [4, 4, 2]

    assert [r.plan.num_workers for r in reports] == [4, 4, 2]

    assert all(
        task.status == TaskStatus.COMPLETED
        for task in executed
    )


def test_duplicate_tasks_across_batches() -> None:
    task1 = Task("A", 1, 1, lambda: None)
    task2 = Task("A", 1, 1, lambda: None)

    with pytest.raises(DuplicateTaskError):
        run_batched_adaptive(
            [task1, task2], [], "IO-bound",
            FifoStrategy, Worker, batch_size=1
        )

    assert task1.status == TaskStatus.PENDING
    assert task2.status == TaskStatus.PENDING


def test_invalid_task_state() -> None:
    task = Task("A", 1, 1, lambda: None)
    task.start()

    with pytest.raises(InvalidTaskStateError):
        run_batched_adaptive(
            [task], [], "IO-bound",
            FifoStrategy, Worker, batch_size=1
        )


@pytest.mark.parametrize("enable_feedback, expected_workers", [
    (True, 2),
    (False, 4)
])
def test_adaptation_between_batches(
        monkeypatch, enable_feedback, expected_workers
) -> None:
    tasks = [
        Task(str(i), 1, 1, lambda: None)
        for i in range(8)
    ]

    results = [
        BenchmarkResult("IO-bound", 4, "Threads", 4, 8.0, 2.0),
        BenchmarkResult("IO-bound", 4, "Threads", 2, 8.0, 4.0)
    ]

    clock = iter([0.0, 10.0, 10.0, 14.0])

    monkeypatch.setattr(
        batched_executor,
        "perf_counter",
        lambda: next(clock)
    )

    reports, executed = run_batched_adaptive(
        tasks,
        results,
        "IO-bound",
        FifoStrategy,
        Worker,
        batch_size=4,
        enable_feedback=enable_feedback
    )

    assert len(reports) == 2
    assert reports[0].plan.num_workers == 4
    assert reports[1].plan.num_workers == expected_workers

    assert len(executed) == 8

    assert all(
        task.status == TaskStatus.COMPLETED
        for task in executed
    )
