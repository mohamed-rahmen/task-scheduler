from dataclasses import dataclass
from execution_plan import ExecutionPlan


@dataclass(frozen=True)
class BatchExecutionReport:
    batch_number: int
    plan: ExecutionPlan
    duration: float
    executed_tasks: int
    completed_tasks: int
