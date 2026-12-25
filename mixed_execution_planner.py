from task import Task
from workload_type import WorkloadType
from benchmark_result import BenchmarkResult
from execution_plan import ExecutionPlan
from execution_planner import build_execution_plan


def build_mixed_execution_plans(
        groups: dict[WorkloadType, list[Task]],
        results: list[BenchmarkResult],
        tolerance: float = 0.05,
        allow_fallback: bool = False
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
            allow_fallback
        )

        plans[workload_type] = plan

    return plans
