from benchmark_result import BenchmarkResult
from execution_plan import ExecutionPlan
from adaptive_selector import select_balanced
from profile_match import ProfileMatch, classify_profile_match
from exceptions import (
    InsufficientBenchmarkDataError,
    NoMatchingBenchmarkResultsError
)
from resource_limits import ResourceLimits


def build_execution_plan(
        results: list[BenchmarkResult],
        workload: str,
        num_tasks: int,
        tolerance: float = 0.05,
        allow_fallback: bool = False, limits: ResourceLimits | None = None
) -> ExecutionPlan:
    if num_tasks <= 0:
        raise ValueError("No pending tasks")
    if limits is not None:
        results = [
            result for result in results
            if limits.allows(
                result.execution_method,
                result.num_workers
            )
        ]
    try:
        selected = select_balanced(
            results, workload, num_tasks, tolerance
        )

    except NoMatchingBenchmarkResultsError:
        if not allow_fallback:
            raise

        selected = None

    if selected is None:
        match = ProfileMatch.INSUFFICIENT
    else:
        match = classify_profile_match(
            num_tasks, selected.num_tasks
        )

    if match == ProfileMatch.INSUFFICIENT:

        if not allow_fallback:
            raise InsufficientBenchmarkDataError(
                "Benchmark data is too far from requested workload"
            )

        return ExecutionPlan(
            workload, num_tasks, "Threads", 1,
            match, selected
        )

    return ExecutionPlan(
        workload, num_tasks,
        selected.execution_method,
        selected.num_workers,
        match, selected
    )
