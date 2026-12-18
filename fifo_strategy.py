from scheduling_strategy import SchedulingStrategy
from task import Task


class FifoStrategy(SchedulingStrategy):
    def select_task(self, tasks: list[Task]) -> Task | None:
        if not tasks:
            return None
        return tasks[0]
