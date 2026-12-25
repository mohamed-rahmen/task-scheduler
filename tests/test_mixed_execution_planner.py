from task import Task
from workload_type import WorkloadType
from workload_grouper import group_tasks_by_workload
from benchmark_result import BenchmarkResult
from mixed_execution_planner import build_mixed_execution_plans
import pytest
from exceptions import NoMatchingBenchmarkResultsError

def test_mixed_execution_plans() -> None:

    tasks = [
        Task("A", 5, 1, lambda: None, WorkloadType.CPU_BOUND),
        Task("B", 5, 1, lambda: None, WorkloadType.CPU_BOUND),
        Task("C", 5, 1, lambda: None, WorkloadType.IO_BOUND),
        Task("D", 5, 1, lambda: None, WorkloadType.IO_BOUND),
        Task("E", 5, 1, lambda: None)
    ]

    results = [
        BenchmarkResult("CPU-bound", 2, "Processes", 2, 4.0, 2.0),
        BenchmarkResult("IO-bound", 2, "Threads", 2, 4.0, 2.0)
    ]

    groups = group_tasks_by_workload(tasks)

    plans = build_mixed_execution_plans(
        groups, results, allow_fallback=True
    )

    assert len(plans) == 3

    assert plans[WorkloadType.CPU_BOUND].execution_method == "Processes"
    assert plans[WorkloadType.IO_BOUND].execution_method == "Threads"
    assert plans[WorkloadType.UNKNOWN].num_workers == 1
    assert plans[WorkloadType.UNKNOWN].execution_method == "Threads"


def test_empty_mixed_execution_plans() -> None:
    groups = group_tasks_by_workload([])

    plans = build_mixed_execution_plans(groups, [])

    assert plans == {}

def test_unknown_without_fallback() -> None:
    task = Task("A", 5, 1, lambda: None)

    groups = group_tasks_by_workload([task])

    with pytest.raises(NoMatchingBenchmarkResultsError):
        build_mixed_execution_plans(
            groups, [], allow_fallback=False
        )