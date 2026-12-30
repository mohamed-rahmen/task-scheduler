from task import Task
from task_status import TaskStatus
from exceptions import DuplicateTaskError, InvalidTaskStateError
from time import perf_counter
from task_schedule import TaskScheduler
from execution_plan import ExecutionPlan
from adaptive_executor import execute_plan
from batch_execution_report import BatchExecutionReport
from collections.abc import Callable
from scheduling_strategy import SchedulingStrategy
from worker import Worker
from benchmark_result import BenchmarkResult
from execution_planner import build_execution_plan
from resource_limits import ResourceLimits
from runtime_feedback import update_runtime_results


def split_batches(
        tasks: list[Task],
        batch_size: int
) -> list[list[Task]]:
    if batch_size <= 0:
        raise ValueError("Batch size must be positive")

    batches: list[list[Task]] = []

    for i in range(0, len(tasks), batch_size):
        batches.append(tasks[i:i + batch_size])

    return batches


def _validate_tasks(tasks: list[Task]) -> None:
    seen_ids: set[str] = set()

    for task in tasks:
        if task.status != TaskStatus.PENDING:
            raise InvalidTaskStateError("Task must be pending")

        if task.task_id in seen_ids:
            raise DuplicateTaskError("Duplicate task ID")

        seen_ids.add(task.task_id)


def _execute_batch(scheduler: TaskScheduler, plan: ExecutionPlan, batch_number: int) -> tuple[
    BatchExecutionReport, list[Task]]:
    start = perf_counter()
    executed = execute_plan(scheduler, plan)
    duration = perf_counter() - start
    completed = sum(
        task.status == TaskStatus.COMPLETED
        for task in executed
    )

    report = BatchExecutionReport(
        batch_number,
        plan,
        duration,
        len(executed),
        completed
    )

    return report, executed


def run_batched_adaptive(
        tasks: list[Task],
        results: list[BenchmarkResult],
        workload: str,
        strategy_factory: Callable[[], SchedulingStrategy],
        worker_factory: Callable[[], Worker],
        batch_size: int = 16,
        tolerance: float = 0.05,
        allow_fallback: bool = False,
        limits: ResourceLimits | None = None,
        enable_feedback: bool = True
) -> tuple[list[BatchExecutionReport], list[Task]]:
    _validate_tasks(tasks)
    batches = split_batches(tasks, batch_size)
    reports: list[BatchExecutionReport] = []
    executed: list[Task] = []
    runtime_results = results.copy()
    for batch_number, batch in enumerate(batches, start=1):

        scheduler = TaskScheduler(
            strategy_factory(), worker_factory()
        )
        for task in batch:
            scheduler.add_task(task)
        plan = build_execution_plan(
            runtime_results, workload, len(batch),
            tolerance, allow_fallback, limits=limits
        )
        report, batch_executed = _execute_batch(
            scheduler, plan, batch_number
        )
        reports.append(report)
        executed.extend(batch_executed)
        if enable_feedback:
            runtime_results = update_runtime_results(
                runtime_results, report
            )
    return reports, executed
