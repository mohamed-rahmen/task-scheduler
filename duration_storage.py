import json
from pathlib import Path
from duration_estimator import DurationEstimator


def save_duration_history(estimator: DurationEstimator, file_path: str | Path) -> None:
    history = estimator.get_history()
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(history, file, indent=4)


def load_duration_history(file_path: str | Path) -> DurationEstimator:
    estimator = DurationEstimator()
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            history = json.load(file)

    except FileNotFoundError:
        return estimator
    for operation_key, durations in history.items():
        for duration in durations:
            estimator.record(operation_key, duration)
            
    return estimator
