from task import Task
from workload_type import WorkloadType
from benchmark_result import BenchmarkResult
from execution_plan import ExecutionPlan
from execution_planner import build_execution_plan
from resource_limits import ResourceLimits


def build_mixed_execution_plans(
        groups: dict[WorkloadType, list[Task]],
        results: list[BenchmarkResult],
        tolerance: float = 0.05,
        allow_fallback: bool = False,
        limits: ResourceLimits | None = None
) -> dict[WorkloadType, ExecutionPlan]:
    plans: dict[WorkloadType, ExecutionPlan] = {}

    for workload_type, tasks in groups.items():

        if not tasks:
            continue

        if workload_type == WorkloadType.UNKNOWN:
            available_results = []
        else:
            available_results = results

        plan = build_execution_plan(
            available_results,
            workload_type.value,
            len(tasks),
            tolerance,
            allow_fallback,
            limits=limits
        )

        plans[workload_type] = plan

    return plans
