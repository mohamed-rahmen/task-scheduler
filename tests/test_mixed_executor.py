from task import Task
from task_status import TaskStatus
from workload_type import WorkloadType
from fifo_strategy import FifoStrategy
from worker import Worker
from benchmark_result import BenchmarkResult
from mixed_executor import run_mixed_adaptive
import pytest
from exceptions import DuplicateTaskError, NoMatchingBenchmarkResultsError
from mixed_executor import run_mixed_concurrent
from threading import Barrier
import mixed_executor
from workload_classifier import WorkloadClassifier
from resource_limits import ResourceLimits
from resource_budget import ResourceBudget
from threading import Lock


def mixed_io_work() -> None:
    pass


def mixed_work() -> None:
    pass


@pytest.mark.parametrize("concurrent", [False, True])
def test_run_mixed_adaptive(concurrent: bool) -> None:
    tasks = [
        Task("A", 5, 1, mixed_work, WorkloadType.CPU_BOUND),
        Task("B", 5, 1, mixed_work, WorkloadType.CPU_BOUND),
        Task("C", 5, 1, mixed_work, WorkloadType.IO_BOUND),
        Task("D", 5, 1, mixed_work, WorkloadType.IO_BOUND),
        Task("E", 5, 1, mixed_work)
    ]
    results = [
        BenchmarkResult("CPU-bound", 2, "Processes", 2, 4.0, 2.0),
        BenchmarkResult("IO-bound", 2, "Threads", 2, 4.0, 2.0)
    ]
    if concurrent:
        plans, executed = run_mixed_concurrent(
            tasks, results, FifoStrategy, Worker,
            allow_fallback=True
        )
    else:
        plans, executed = run_mixed_adaptive(
            tasks, results, FifoStrategy(), Worker(),
            allow_fallback=True
        )
    assert len(plans) == 3
    assert len(executed) == 5

    assert {task.task_id for task in executed} == {
        "A", "B", "C", "D", "E"
    }
    assert all(
        task.status == TaskStatus.COMPLETED
        for task in tasks
    )


def test_mixed_duplicate_task_id() -> None:
    tasks = [
        Task("A", 5, 1, mixed_work, WorkloadType.CPU_BOUND),
        Task("A", 5, 1, mixed_work, WorkloadType.IO_BOUND)
    ]

    with pytest.raises(DuplicateTaskError):
        run_mixed_adaptive(
            tasks, [], FifoStrategy(), Worker()
        )

    assert all(
        task.status == TaskStatus.PENDING
        for task in tasks
    )


def test_mixed_invalid_plan() -> None:
    tasks = [
        Task("A", 5, 1, mixed_work, WorkloadType.CPU_BOUND),
        Task("B", 5, 1, mixed_work)
    ]

    results = [
        BenchmarkResult("CPU-bound", 1, "Processes", 1, 4.0, 2.0)
    ]

    with pytest.raises(NoMatchingBenchmarkResultsError):
        run_mixed_adaptive(
            tasks, results, FifoStrategy(), Worker()
        )

    assert all(
        task.status == TaskStatus.PENDING
        for task in tasks
    )


def test_groups_run_concurrently(monkeypatch) -> None:
    barrier = Barrier(2)

    def fake_execute_plan(scheduler, plan):
        barrier.wait(timeout=5)
        return scheduler.run_all()

    monkeypatch.setattr(
        mixed_executor,
        "execute_plan",
        fake_execute_plan
    )

    tasks = [
        Task("A", 5, 1, mixed_work, WorkloadType.CPU_BOUND),
        Task("B", 5, 1, mixed_work, WorkloadType.IO_BOUND)
    ]

    plans, executed = run_mixed_concurrent(
        tasks, [], FifoStrategy, Worker,
        allow_fallback=True,
        max_concurrent_groups=2
    )

    assert len(executed) == 2
    assert all(
        task.status == TaskStatus.COMPLETED
        for task in executed
    )


@pytest.mark.parametrize("max_groups", [0, -1])
def test_invalid_max_concurrent_groups(max_groups: int) -> None:
    with pytest.raises(ValueError):
        run_mixed_concurrent(
            [], [], FifoStrategy, Worker,
            max_concurrent_groups=max_groups
        )


def test_mixed_execution_with_classifier() -> None:
    classifier = WorkloadClassifier()

    classifier.register(mixed_work, WorkloadType.CPU_BOUND)
    classifier.register(mixed_io_work, WorkloadType.IO_BOUND)

    tasks = [
        Task("A", 5, 1, mixed_work),
        Task("B", 5, 1, mixed_io_work)
    ]

    results = [
        BenchmarkResult("CPU-bound", 1, "Processes", 1, 5.0, 5.0),
        BenchmarkResult("IO-bound", 1, "Threads", 1, 5.0, 5.0)
    ]

    plans, executed = run_mixed_concurrent(
        tasks, results, FifoStrategy, Worker,
        classifier=classifier
    )

    assert plans[WorkloadType.CPU_BOUND].execution_method == "Processes"
    assert plans[WorkloadType.IO_BOUND].execution_method == "Threads"

    assert WorkloadType.UNKNOWN not in plans

    assert len(executed) == 2
    assert all(
        task.status == TaskStatus.COMPLETED
        for task in tasks
    )


def test_mixed_concurrent_shared_budget(monkeypatch) -> None:
    tasks = [
        Task("A", 1, 1, lambda: None, WorkloadType.CPU_BOUND),
        Task("B", 1, 1, lambda: None, WorkloadType.CPU_BOUND),
        Task("C", 1, 1, lambda: None, WorkloadType.IO_BOUND),
        Task("D", 1, 1, lambda: None, WorkloadType.IO_BOUND)
    ]

    results = [
        BenchmarkResult("CPU-bound", 2, "Threads", 2, 4.0, 2.0),
        BenchmarkResult("IO-bound", 2, "Threads", 2, 4.0, 2.0)
    ]

    reservations = []
    lock = Lock()
    original_reserve = ResourceBudget.reserve

    def tracked_reserve(self, execution_method, num_workers):
        with lock:
            reservations.append(self)

        return original_reserve(self, execution_method, num_workers)

    monkeypatch.setattr(ResourceBudget, "reserve", tracked_reserve)

    plans, executed = run_mixed_concurrent(
        tasks, results, FifoStrategy, Worker,
        limits=ResourceLimits(1, 2)
    )

    assert len(executed) == 4
    assert all(task.status == TaskStatus.COMPLETED for task in executed)

    assert len(reservations) == 2
    assert reservations[0] is reservations[1]
