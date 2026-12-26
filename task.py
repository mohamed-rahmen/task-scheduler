from collections.abc import Callable
from task_status import TaskStatus
from exceptions import InvalidTaskStateError
from time import perf_counter
from task_execution_result import TaskExecutionResult
from workload_type import WorkloadType


class Task:
    def __init__(self, task_id: str, estimated_duration: float, priority: int,
                 function: Callable[[], None], workload_type: WorkloadType = WorkloadType.UNKNOWN,
                 operation_key: str | None = None) -> None:
        self._status = TaskStatus.PENDING
        self.task_id = task_id
        self.estimated_duration = estimated_duration
        self.priority = priority
        self.function = function
        self._started_at: float | None = None
        self._actual_duration: float | None = None
        self._workload_type = workload_type
        self.operation_key = operation_key

    @property
    def status(self) -> TaskStatus:
        return self._status

    @property
    def workload_type(self) -> WorkloadType:
        return self._workload_type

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

    def apply_execution_result(
            self, result: TaskExecutionResult
    ) -> None:
        if self._status != TaskStatus.RUNNING:
            raise InvalidTaskStateError(
                "Task must be running"
            )

        if result.task_id != self.task_id:
            raise ValueError("Task ID mismatch")

        if result.status not in (
                TaskStatus.COMPLETED,
                TaskStatus.FAILED
        ):
            raise InvalidTaskStateError(
                "Invalid execution result"
            )

        self._actual_duration = result.actual_duration
        self._status = result.status

    def fail_execution(self) -> None:
        if self._status != TaskStatus.RUNNING:
            raise InvalidTaskStateError(
                "Task must be running"
            )

        self._actual_duration = None
        self._status = TaskStatus.FAILED
