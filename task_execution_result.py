from dataclasses import dataclass
from task_status import TaskStatus


@dataclass(frozen=True)
class TaskExecutionResult:
    task_id: str
    status: TaskStatus
    actual_duration: float