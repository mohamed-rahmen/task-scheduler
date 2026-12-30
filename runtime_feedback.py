from dataclasses import replace
from math import isfinite

from benchmark_result import BenchmarkResult
from batch_execution_report import BatchExecutionReport
from profile_match import ProfileMatch


def update_runtime_results(
        results: list[BenchmarkResult],
        report: BatchExecutionReport
) -> list[BenchmarkResult]:
    reference = report.plan.benchmark_result

    if reference is None:
        return results.copy()

    if report.plan.match != ProfileMatch.EXACT:
        return results.copy()

    if report.completed_tasks != report.plan.requested_tasks:
        return results.copy()

    if not isfinite(report.duration) or report.duration <= 0:
        return results.copy()

    new_duration = (reference.duration + report.duration) / 2
    updated_result = replace(
        reference,
        duration=new_duration
    )
    updated_results = [
        result for result in results
        if not (
                result.workload == reference.workload
                and result.num_tasks == reference.num_tasks
                and result.execution_method == reference.execution_method
                and result.num_workers == reference.num_workers
        )
    ]
    updated_results.append(updated_result)
    return updated_results
