import pytest
import benchmark_calibrator
from benchmark_calibrator import calibrate
from resource_limits import ResourceLimits


@pytest.fixture
def mock_benchmark(monkeypatch) -> None:
    def fake_benchmark(workers, function, method,
                       repeats, num_tasks):
        return 8.0 / workers

    monkeypatch.setattr(
        benchmark_calibrator,
        "benchmark_median",
        fake_benchmark
    )


def test_calibrate(mock_benchmark) -> None:
    results = calibrate("CPU-bound", lambda: None, 50)

    assert len(results) == 8
    assert all(result.num_tasks == 50 for result in results)
    assert all(result.workload == "CPU-bound" for result in results)
    assert all(result.baseline == 8.0 for result in results)


def test_calibrate_worker_limit(mock_benchmark) -> None:
    results = calibrate("CPU-bound", lambda: None, 3)

    assert len(results) == 4
    assert all(result.num_workers <= 3 for result in results)


@pytest.mark.parametrize(
    "num_tasks, repeats",
    [
        (0, 5),
        (-1, 5),
        (50, 0),
        (50, -1)
    ]
)
def test_calibrate_invalid_input(num_tasks, repeats) -> None:
    with pytest.raises(ValueError):
        calibrate(
            "CPU-bound",
            lambda: None,
            num_tasks,
            repeats
        )


def test_calibrate_respects_limits(mock_benchmark) -> None:
    limits = ResourceLimits(2, 4)

    results = calibrate(
        "CPU-bound",
        lambda: None,
        50,
        limits=limits
    )

    assert len(results) == 5

    assert {
               (result.execution_method, result.num_workers)
               for result in results
           } == {
               ("Threads", 1),
               ("Threads", 2),
               ("Threads", 4),
               ("Processes", 1),
               ("Processes", 2)
           }
