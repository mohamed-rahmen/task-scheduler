from collections.abc import Callable
from task_status import TaskStatus
from exceptions import InvalidTaskStateError


class Task:
    def __init__(self, task_id: str, estimated_duration: float, priority: int,
                 function: Callable[[], None]) -> None:
        self._status = TaskStatus.PENDING
        self.task_id = task_id
        self.estimated_duration = estimated_duration
        self.priority = priority
        self.function = function

    @property
    def status(self) -> TaskStatus:
        return self._status

    def start(self) -> None:
        if self._status != TaskStatus.PENDING:
            raise InvalidTaskStateError("Only pending tasks can be started.")
        self._status = TaskStatus.RUNNING

    def fail(self) -> None:
        if self._status != TaskStatus.RUNNING:
            raise InvalidTaskStateError("Only running tasks can be failed.")
        self._status = TaskStatus.FAILED

    def complete(self) -> None:
        if self._status != TaskStatus.RUNNING:
            raise InvalidTaskStateError("Only running tasks can be completed.")
        self._status = TaskStatus.COMPLETED

