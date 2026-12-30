from task import Task
from task_schedule import TaskScheduler
from scheduling_strategy import SchedulingStrategy
from worker import Worker
from workload_type import WorkloadType
from exceptions import DuplicateTaskError
from benchmark_result import BenchmarkResult
from execution_plan import ExecutionPlan
from workload_grouper import group_tasks_by_workload
from mixed_execution_planner import build_mixed_execution_plans
from adaptive_executor import execute_plan
from typing import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from workload_classifier import WorkloadClassifier
from resource_limits import ResourceLimits
from resource_budget import ResourceBudget


def _build_schedulers(
        groups: dict[WorkloadType, list[Task]],
        strategy_factory: Callable[[], SchedulingStrategy],
        worker_factory: Callable[[], Worker]
) -> dict[WorkloadType, TaskScheduler]:
    schedulers: dict[WorkloadType, TaskScheduler] = {}
    seen_ids: set[str] = set()
    for workload_type, tasks in groups.items():
        if not tasks:
            continue
        scheduler = TaskScheduler(
            strategy_factory(), worker_factory()
        )
        for task in tasks:
            if task.task_id in seen_ids:
                raise DuplicateTaskError("Duplicate task ID")
            scheduler.add_task(task)
            seen_ids.add(task.task_id)
        schedulers[workload_type] = scheduler
    return schedulers


def run_mixed_adaptive(
        tasks: list[Task],
        results: list[BenchmarkResult],
        strategy: SchedulingStrategy,
        worker: Worker,
        tolerance: float = 0.05,
        allow_fallback: bool = False, classifier: WorkloadClassifier | None = None,
        limits: ResourceLimits | None = None
) -> tuple[dict[WorkloadType, ExecutionPlan], list[Task]]:
    groups = group_tasks_by_workload(tasks, classifier)
    schedulers = _build_schedulers(
        groups, lambda: strategy, lambda: worker
    )
    plans = build_mixed_execution_plans(
        groups, results, tolerance, allow_fallback, limits=limits
    )
    executed: list[Task] = []
    for workload_type, plan in plans.items():
        scheduler = schedulers[workload_type]
        executed.extend(execute_plan(scheduler, plan))
    return plans, executed


def run_mixed_concurrent(
        tasks: list[Task],
        results: list[BenchmarkResult],
        strategy_factory: Callable[[], SchedulingStrategy],
        worker_factory: Callable[[], Worker],
        tolerance: float = 0.05,
        allow_fallback: bool = False,
        max_concurrent_groups: int = 2, classifier: WorkloadClassifier | None = None,
        limits: ResourceLimits | None = None
) -> tuple[dict[WorkloadType, ExecutionPlan], list[Task]]:
    if max_concurrent_groups <= 0:
        raise ValueError("Number of concurrent groups must be positive")

    groups = group_tasks_by_workload(tasks, classifier)

    schedulers = _build_schedulers(
        groups, strategy_factory, worker_factory
    )

    plans = build_mixed_execution_plans(
        groups, results, tolerance, allow_fallback, limits=limits
    )
    budget = ResourceBudget(limits) if limits is not None else None
    executed: list[Task] = []

    with ThreadPoolExecutor(
            max_workers=max_concurrent_groups
    ) as executor:

        futures = []

        for workload_type, plan in plans.items():
            future = executor.submit(
                _execute_with_limits,
                schedulers[workload_type],
                plan,
                budget
            )

            futures.append(future)

        for future in as_completed(futures):
            executed.extend(future.result())

    return plans, executed


def _execute_with_limits(
        scheduler: TaskScheduler,
        plan: ExecutionPlan,
        budget: ResourceBudget | None
) -> list[Task]:
    if budget is None:
        return execute_plan(scheduler, plan)

    with budget.reserve(plan.execution_method, plan.num_workers):
        return execute_plan(scheduler, plan)
