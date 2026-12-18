from enum import Enum


class TaskStatus(Enum):
    COMPLETED = "completed"
    FAILED = "failed"
    RUNNING = "running"
    PENDING = "pending"

