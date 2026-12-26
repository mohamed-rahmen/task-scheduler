from statistics import median
from math import isfinite


class DurationEstimator:

    def __init__(self) -> None:
        self._history: dict[str, list[float]] = {}

    def record(self, operation_key: str, duration: float) -> None:

        if not isfinite(duration) or duration < 0:
            raise ValueError("Invalid duration")

        if operation_key not in self._history:
            self._history[operation_key] = []

        self._history[operation_key].append(duration)

    def estimate(self, operation_key: str, default: float) -> float:

        durations = self._history.get(operation_key)

        if not durations:
            return default

        return median(durations)

    def get_history(self) -> dict[str, list[float]]:

        history: dict[str, list[float]] = {}
        for operation_key, durations in self._history.items():
            history[operation_key] = durations.copy()
        return history
