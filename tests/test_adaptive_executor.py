import pytest

from adaptive_executor import run_adaptive
from benchmark_result import BenchmarkResult
from task_schedule import TaskScheduler
from fifo_strategy import FifoStrategy
from task import Task
from task_status import TaskStatus
from worker import Worker
from exceptions import InsufficientBenchmarkDataError
from profile_match import ProfileMatch
import calibration_service
from adaptive_executor import run_calibrated_adaptive
from resource_limits import ResourceLimits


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

    assert selected.benchmark_result is result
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


def test_adaptive_approximate_profile() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())
    for i in range(3):
        scheduler.add_task(Task(str(i), 1, 1, adaptive_work))
    result = BenchmarkResult(
        "CPU-bound", 4, "Threads", 2, 4.0, 2.0)
    selected, executed = run_adaptive(scheduler, [result], "CPU-bound")
    assert selected.requested_tasks == 3
    assert selected.benchmark_result is result
    assert len(executed) == 3
    assert scheduler.pending_count == 0


def test_adaptive_insufficient_profile() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())
    for i in range(50):
        scheduler.add_task(Task(str(i), 1, 1, adaptive_work))
    result = BenchmarkResult("CPU-bound", 32, "Processes", 4, 8.0, 4.0)
    with pytest.raises(InsufficientBenchmarkDataError):
        run_adaptive(scheduler, [result], "CPU-bound")
    assert scheduler.pending_count == 50


def test_adaptive_fallback() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())
    for i in range(50):
        scheduler.add_task(Task(str(i), 1, 1, adaptive_work))
    result = BenchmarkResult("CPU-bound", 32, "Processes", 4, 8.0, 4.0)
    plan, executed = run_adaptive(scheduler, [result], "CPU-bound", allow_fallback=True)
    assert plan.match == ProfileMatch.INSUFFICIENT
    assert plan.execution_method == "Threads"
    assert plan.num_workers == 1
    assert len(executed) == 50
    assert scheduler.pending_count == 0
    assert all(task.status == TaskStatus.COMPLETED for task in executed)


def test_adaptive_fallback_without_profile() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())
    for i in range(3):
        scheduler.add_task(Task(str(i), 1, 1, adaptive_work))

    plan, executed = run_adaptive(scheduler, [], "CPU-bound", allow_fallback=True)
    assert plan.match == ProfileMatch.INSUFFICIENT
    assert plan.execution_method == "Threads"
    assert plan.num_workers == 1
    assert plan.benchmark_result is None
    assert len(executed) == 3
    assert scheduler.pending_count == 0
    assert all(task.status == TaskStatus.COMPLETED for task in executed)


def test_run_calibrated_adaptive(monkeypatch) -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())

    for i in range(3):
        scheduler.add_task(Task(str(i), 1, 1, adaptive_work))

    result = BenchmarkResult(
        "IO-bound", 3, "Threads", 2, 3.0, 2.0
    )

    def fake_calibrate(workload, function, num_tasks, repeats, limits=None):
        return [result]

    monkeypatch.setattr(
        calibration_service,
        "calibrate",
        fake_calibrate
    )

    plan, executed, new_results = run_calibrated_adaptive(
        scheduler, [], "IO-bound", lambda: None
    )

    assert plan.match == ProfileMatch.EXACT
    assert plan.num_workers == 2
    assert new_results == [result]
    assert len(executed) == 3
    assert scheduler.pending_count == 0
    assert all(task.status == TaskStatus.COMPLETED for task in executed)


def test_run_calibrated_adaptive_respects_limits() -> None:
    scheduler = TaskScheduler(FifoStrategy(), Worker())

    for i in range(4):
        scheduler.add_task(
            Task(str(i), 1, 1, lambda: None)
        )

    results = [
        BenchmarkResult("CPU-bound", 4, "Processes", 4, 8.0, 1.0),
        BenchmarkResult("CPU-bound", 4, "Threads", 2, 8.0, 4.0)
    ]

    plan, executed, new_results = run_calibrated_adaptive(
        scheduler,
        results,
        "CPU-bound",
        lambda: None,
        limits=ResourceLimits(1, 2)
    )

    assert plan.execution_method == "Threads"
    assert plan.num_workers == 2
    assert len(executed) == 4
    assert all(task.status == TaskStatus.COMPLETED for task in executed)
    assert new_results == []
