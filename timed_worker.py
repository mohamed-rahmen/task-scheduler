from time import perf_counter
from threading import Lock
from statistics import mean

from worker import Worker
from task import Task


class TimedWorker(Worker):

    def __init__(self) -> None:
        super().__init__()

        self._started_at = 0.0
        self._waiting_times: list[float] = []
        self._completion_times: list[float] = []
        self._lock = Lock()

    def begin_measurement(self) -> None:
        self._started_at = perf_counter()

    def execute(self, task: Task) -> None:
        started = perf_counter()

        super().execute(task)

        finished = perf_counter()

        with self._lock:
            self._waiting_times.append(
                started - self._started_at
            )

            self._completion_times.append(
                finished - self._started_at
            )

    @property
    def average_waiting_time(self) -> float:
        return mean(self._waiting_times) if self._waiting_times else 0.0

    @property
    def average_completion_time(self) -> float:
        return mean(self._completion_times) if self._completion_times else 0.0
