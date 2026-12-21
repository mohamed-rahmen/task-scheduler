from collections.abc import Callable
from task_status import TaskStatus
from exceptions import InvalidTaskStateError
from time import perf_counter


class Task:
    def __init__(self, task_id: str, estimated_duration: float, priority: int,
                 function: Callable[[], None]) -> None:
        self._status = TaskStatus.PENDING
        self.task_id = task_id
        self.estimated_duration = estimated_duration
        self.priority = priority
        self.function = function
        self._started_at: float | None = None
        self._actual_duration: float | None = None

    @property
    def status(self) -> TaskStatus:
        return self._status

    def start(self) -> None:
        if self._status != TaskStatus.PENDING:
            raise InvalidTaskStateError("Only pending tasks can be started.")
        self._status = TaskStatus.RUNNING
        self._started_at = perf_counter()

    def fail(self) -> None:
        if self._status != TaskStatus.RUNNING:
            raise InvalidTaskStateError("Only running tasks can be failed.")
        assert self._started_at is not None
        self._actual_duration = perf_counter() - self._started_at
        self._status = TaskStatus.FAILED


    def complete(self) -> None:
        if self._status != TaskStatus.RUNNING:
            raise InvalidTaskStateError("Only running tasks can be completed.")
        assert self._started_at is not None
        self._actual_duration = perf_counter() - self._started_at
        self._status = TaskStatus.COMPLETED



    @property
    def actual_duration(self) -> float | None:
        return self._actual_duration
