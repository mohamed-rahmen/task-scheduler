from typing import Callable
from task import Task
from workload_type import WorkloadType


class WorkloadClassifier:

    def __init__(self) -> None:
        self._registry: dict[Callable[[], None], WorkloadType] = {}

    def register(
            self,
            function: Callable[[], None],
            workload_type: WorkloadType
    ) -> None:

        self._registry[function] = workload_type

    def classify(self, task: Task) -> WorkloadType:

        if task.workload_type != WorkloadType.UNKNOWN:
            return task.workload_type

        return self._registry.get(
            task.function, WorkloadType.UNKNOWN
        )