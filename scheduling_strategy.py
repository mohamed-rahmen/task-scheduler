from abc import ABC, abstractmethod
from task import Task


class SchedulingStrategy(ABC):

    @abstractmethod
    def select_task(self,tasks: list[Task]) -> Task | None:
        pass
