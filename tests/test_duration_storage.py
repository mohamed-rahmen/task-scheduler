from duration_estimator import DurationEstimator
from duration_storage import (
    save_duration_history,
    load_duration_history
)


def test_duration_storage(tmp_path) -> None:

    estimator = DurationEstimator()

    estimator.record("resize", 2.0)
    estimator.record("resize", 4.0)
    estimator.record("download", 8.0)

    file_path = tmp_path / "history.json"

    save_duration_history(estimator, file_path)

    loaded = load_duration_history(file_path)

    assert loaded.get_history() == estimator.get_history()
    assert loaded.estimate("resize", 5.0) == 3.0


def test_missing_duration_history(tmp_path) -> None:

    file_path = tmp_path / "missing.json"

    estimator = load_duration_history(file_path)

    assert estimator.get_history() == {}
    assert estimator.estimate("resize", 5.0) == 5.0