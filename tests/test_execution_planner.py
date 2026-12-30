import pytest

from execution_planner import build_execution_plan
from benchmark_result import BenchmarkResult
from profile_match import ProfileMatch
from exceptions import InsufficientBenchmarkDataError
from resource_limits import ResourceLimits


@pytest.mark.parametrize(
    "num_tasks, match, method, workers",
    [
        (32, ProfileMatch.EXACT, "Processes", 4),
        (30, ProfileMatch.APPROXIMATE, "Processes", 4),
        (500, ProfileMatch.INSUFFICIENT, "Threads", 1)
    ]
)
def test_build_execution_plan(
        num_tasks, match, method, workers
) -> None:
    result = BenchmarkResult(
        "CPU-bound", 32, "Processes", 4, 8.0, 4.0
    )
    plan = build_execution_plan(
        [result], "CPU-bound", num_tasks,
        allow_fallback=True
    )
    assert plan.requested_tasks == num_tasks
    assert plan.match == match
    assert plan.execution_method == method
    assert plan.num_workers == workers
    assert plan.benchmark_result is result


def test_plan_without_benchmark() -> None:
    plan = build_execution_plan(
        [], "CPU-bound", 500,
        allow_fallback=True
    )

    assert plan.match == ProfileMatch.INSUFFICIENT
    assert plan.execution_method == "Threads"
    assert plan.num_workers == 1
    assert plan.benchmark_result is None
    assert plan.task_gap is None


def test_plan_without_fallback_permission() -> None:
    result = BenchmarkResult(
        "CPU-bound", 32, "Processes", 4, 8.0, 4.0
    )

    with pytest.raises(InsufficientBenchmarkDataError):
        build_execution_plan([result], "CPU-bound", 500)


def test_execution_plan_respects_limits() -> None:
    results = [
        BenchmarkResult("CPU-bound", 16, "Processes", 8, 16.0, 2.0),
        BenchmarkResult("CPU-bound", 16, "Processes", 4, 16.0, 5.0),
        BenchmarkResult("CPU-bound", 16, "Threads", 8, 16.0, 3.0)
    ]

    limits = ResourceLimits(4, 8)
    plan = build_execution_plan(
        results, "CPU-bound", 16, limits=limits
    )

    assert plan.execution_method == "Threads"
    assert plan.num_workers == 8
    assert plan.benchmark_result is results[2]
    assert len(results) == 3


def test_resource_limits_fallback() -> None:
    results = [
        BenchmarkResult("CPU-bound", 16, "Processes", 8, 16.0, 2.0)
    ]

    limits = ResourceLimits(2, 4)

    plan = build_execution_plan(
        results, "CPU-bound", 16,
        allow_fallback=True,
        limits=limits
    )

    assert plan.execution_method == "Threads"
    assert plan.num_workers == 1
    assert plan.match == ProfileMatch.INSUFFICIENT
