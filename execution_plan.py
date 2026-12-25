from dataclasses import dataclass
from benchmark_result import BenchmarkResult
from profile_match import ProfileMatch


@dataclass(frozen=True)
class ExecutionPlan:
    workload: str
    requested_tasks: int
    execution_method: str
    num_workers: int
    match: ProfileMatch
    benchmark_result: BenchmarkResult | None

    @property
    def task_gap(self) -> int | None:
        if self.benchmark_result is None:
            return None
        return abs(self.requested_tasks - self.benchmark_result.num_tasks)
