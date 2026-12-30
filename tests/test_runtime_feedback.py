from benchmark_result import BenchmarkResult
from batch_execution_report import BatchExecutionReport
from execution_planner import build_execution_plan
from runtime_feedback import update_runtime_results


def test_update_runtime_results() -> None:
    original = BenchmarkResult(
        "IO-bound", 4, "Threads", 4, 8.0, 2.0
    )

    alternative = BenchmarkResult(
        "IO-bound", 4, "Threads", 2, 8.0, 4.0
    )

    results = [original, alternative]

    plan = build_execution_plan(results, "IO-bound", 4)

    assert plan.num_workers == 4

    report = BatchExecutionReport(
        1, plan, 10.0, 4, 4
    )

    updated = update_runtime_results(results, report)

    assert len(updated) == 2
    assert updated[-1].duration == 6.0

    assert results == [original, alternative]
    assert original.duration == 2.0

    new_plan = build_execution_plan(updated, "IO-bound", 4)

    assert new_plan.num_workers == 2


def test_ignore_failed_batch() -> None:
    result = BenchmarkResult(
        "IO-bound", 4, "Threads", 4, 8.0, 2.0
    )

    plan = build_execution_plan([result], "IO-bound", 4)

    report = BatchExecutionReport(
        1, plan, 10.0, 4, 3
    )

    updated = update_runtime_results([result], report)

    assert updated == [result]


def test_ignore_approximate_batch() -> None:
    result = BenchmarkResult(
        "IO-bound", 4, "Threads", 2, 8.0, 4.0
    )

    plan = build_execution_plan([result], "IO-bound", 3)

    report = BatchExecutionReport(
        1, plan, 10.0, 3, 3
    )

    updated = update_runtime_results([result], report)

    assert updated == [result]
