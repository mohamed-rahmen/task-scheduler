from task_schedule import TaskScheduler
from task import Task
from benchmark_result import BenchmarkResult
from execution_plan import ExecutionPlan
from execution_planner import build_execution_plan
from typing import Callable
from calibration_service import build_calibrated_plan
from resource_limits import ResourceLimits


def run_adaptive(
        scheduler: TaskScheduler,
        results: list[BenchmarkResult],
        workload: str,
        tolerance: float = 0.05,
        allow_fallback: bool = False,
        limits: ResourceLimits | None = None
) -> tuple[ExecutionPlan, list[Task]]:
    plan = build_execution_plan(
        results, workload, scheduler.pending_count,
        tolerance, allow_fallback, limits
    )

    executed = execute_plan(scheduler, plan)

    return plan, executed


def execute_plan(scheduler: TaskScheduler, plan: ExecutionPlan) -> list[Task]:
    if plan.execution_method == "Threads":
        return scheduler.run_concurrent(plan.num_workers)
    elif plan.execution_method == "Processes":
        return scheduler.run_parallel(plan.num_workers)
    else:
        raise ValueError("Unknown execution method")


def run_calibrated_adaptive(
        scheduler: TaskScheduler,
        results: list[BenchmarkResult],
        workload: str,
        function: Callable[[], None],
        tolerance: float = 0.05,
        repeats: int = 5,
        limits: ResourceLimits | None = None
) -> tuple[ExecutionPlan, list[Task], list[BenchmarkResult]]:
    plan, new_results = build_calibrated_plan(
        results, workload, scheduler.pending_count,
        function, tolerance, repeats, limits=limits
    )

    executed = execute_plan(scheduler, plan)

    return plan, executed, new_results
