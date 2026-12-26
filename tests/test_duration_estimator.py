import pytest
from duration_estimator import DurationEstimator


def test_duration_estimation() -> None:

    estimator = DurationEstimator()

    estimator.record("resize", 0.22)
    estimator.record("resize", 0.25)
    estimator.record("resize", 0.24)

    assert estimator.estimate("resize", 5.0) == 0.24


def test_estimation_without_history() -> None:

    estimator = DurationEstimator()

    assert estimator.estimate("resize", 5.0) == 5.0


def test_separate_operation_history() -> None:

    estimator = DurationEstimator()

    estimator.record("resize", 2.0)
    estimator.record("download", 8.0)

    assert estimator.estimate("resize", 5.0) == 2.0
    assert estimator.estimate("download", 5.0) == 8.0


@pytest.mark.parametrize(
    "duration",
    [-1.0, float("inf"), float("nan")]
)
def test_invalid_duration(duration: float) -> None:

    estimator = DurationEstimator()

    with pytest.raises(ValueError):
        estimator.record("resize", duration)

def test_duration_history_copy() -> None:

    estimator = DurationEstimator()
    estimator.record("resize", 2.0)

    history = estimator.get_history()

    history["resize"].append(10.0)

    assert estimator.get_history() == {
        "resize": [2.0]
    }