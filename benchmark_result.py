from dataclasses import dataclass


@dataclass(frozen=True)
class BenchmarkResult:
    workload: str
    num_tasks: int
    execution_method: str
    num_workers: int
    baseline: float
    duration: float

    @property
    def speedup(self) -> float:
        return self.baseline / self.duration

    @property
    def efficiency(self) -> float:
        return (self.speedup / self.num_workers) * 100

    @property
    def throughput(self) -> float:
        return self.num_tasks / self.duration