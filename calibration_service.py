from typing import Callable
from benchmark_result import BenchmarkResult
from benchmark_calibrator import calibrate
from execution_plan import ExecutionPlan
from execution_planner import build_execution_plan
from exceptions import (
    InsufficientBenchmarkDataError,
    NoMatchingBenchmarkResultsError
)
from resource_limits import ResourceLimits


def build_calibrated_plan(
        results: list[BenchmarkResult],
        workload: str,
        num_tasks: int,
        function: Callable[[], None],
        tolerance: float = 0.05,
        repeats: int = 5,
        limits: ResourceLimits | None = None
) -> tuple[ExecutionPlan, list[BenchmarkResult]]:
    try:
        plan = build_execution_plan(
            results, workload, num_tasks, tolerance, limits=limits
        )
        return plan, []

    except (InsufficientBenchmarkDataError,
            NoMatchingBenchmarkResultsError):

        new_results = calibrate(
            workload, function, num_tasks, repeats,limits=limits
        )

        plan = build_execution_plan(
            results + new_results,
            workload, num_tasks, tolerance, limits=limits
        )

        return plan, new_results
