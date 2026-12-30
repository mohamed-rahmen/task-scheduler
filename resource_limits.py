import os
from dataclasses import dataclass


@dataclass(frozen=True)
class ResourceLimits:
    max_processes: int
    max_threads: int

    def __post_init__(self) -> None:
        if self.max_processes <= 0:
            raise ValueError("Number of processes must be positive")

        if self.max_threads <= 0:
            raise ValueError("Number of threads must be positive")

    def allows(self, execution_method: str, num_workers: int) -> bool:

        if execution_method == "Processes":
            return 0 < num_workers <= self.max_processes

        if execution_method == "Threads":
            return 0 < num_workers <= self.max_threads

        return False


def detect_resource_limits() -> ResourceLimits:
    cpu_count = os.process_cpu_count() or 1

    max_processes = min(8, max(1, cpu_count - 1))
    max_threads = min(32, cpu_count * 2)

    return ResourceLimits(max_processes, max_threads)
