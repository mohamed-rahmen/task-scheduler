import calibration_service
from calibration_service import build_calibrated_plan
from benchmark_result import BenchmarkResult
from profile_match import ProfileMatch
from resource_limits import ResourceLimits
from pytest import MonkeyPatch

def test_calibration_not_needed(monkeypatch) -> None:
    result = BenchmarkResult(
        "CPU-bound", 16, "Processes", 4, 8.0, 4.0
    )

    def fake_calibrate(*args, **kwargs):
        raise AssertionError("Calibration should not run")

    monkeypatch.setattr(
        calibration_service,
        "calibrate",
        fake_calibrate
    )

    plan, new_results = build_calibrated_plan(
        [result], "CPU-bound", 16, lambda: None
    )

    assert plan.match == ProfileMatch.EXACT
    assert plan.execution_method == "Processes"
    assert plan.num_workers == 4
    assert new_results == []


def test_calibration_needed(monkeypatch) -> None:
    old_result = BenchmarkResult(
        "CPU-bound", 32, "Processes", 4, 8.0, 4.0
    )

    new_result = BenchmarkResult(
        "CPU-bound", 50, "Processes", 4, 13.0, 6.0
    )

    def fake_calibrate(workload, function, num_tasks, repeats, limits=None):
        assert num_tasks == 50
        assert workload == "CPU-bound"
        return [new_result]

    monkeypatch.setattr(
        calibration_service,
        "calibrate",
        fake_calibrate
    )

    results = [old_result]

    plan, new_results = build_calibrated_plan(
        results, "CPU-bound", 50, lambda: None
    )

    assert plan.match == ProfileMatch.EXACT
    assert plan.benchmark_result is new_result
    assert new_results == [new_result]
    assert results == [old_result]


def test_calibration_without_profile(monkeypatch) -> None:
    new_result = BenchmarkResult(
        "IO-bound", 16, "Threads", 8, 3.2, 0.4
    )

    def fake_calibrate(workload, function, num_tasks, repeats, limits=None):
        return [new_result]

    monkeypatch.setattr(
        calibration_service,
        "calibrate",
        fake_calibrate
    )

    plan, new_results = build_calibrated_plan(
        [], "IO-bound", 16, lambda: None
    )

    assert plan.match == ProfileMatch.EXACT
    assert plan.execution_method == "Threads"
    assert plan.num_workers == 8
    assert new_results == [new_result]


def test_calibration_respects_limits(monkeypatch: MonkeyPatch) -> None:
    limits = ResourceLimits(2, 4)

    old_result = BenchmarkResult(
        "CPU-bound", 16, "Processes", 8, 8.0, 1.0
    )

    new_result = BenchmarkResult(
        "CPU-bound", 16, "Processes", 2, 8.0, 4.0
    )

    def fake_calibrate(workload, function, num_tasks, repeats, limits=None):
        assert limits == ResourceLimits(2, 4)
        return [new_result]

    monkeypatch.setattr(
        calibration_service,
        "calibrate",
        fake_calibrate
    )

    plan, new_results = build_calibrated_plan(
        [old_result], "CPU-bound", 16,
        lambda: None, limits=limits
    )

    assert plan.execution_method == "Processes"
    assert plan.num_workers == 2
    assert new_results == [new_result]
