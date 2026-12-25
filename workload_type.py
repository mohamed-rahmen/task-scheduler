from enum import Enum


class WorkloadType(Enum):
    CPU_BOUND = "CPU-bound"
    IO_BOUND = "IO-bound"
    UNKNOWN = "unknown"
