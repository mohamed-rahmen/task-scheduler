from abc import ABC, abstractmethod

from scheduling_strategy import SchedulingStrategy
from task import Task


class PriorityStrategy(SchedulingStrategy):

    def select_task(self, tasks: list[Task]) -> Task | None:
        if not tasks:
            return None
        best_task = tasks[0]
        for task in tasks:
            if task.priority > best_task.priority:
                best_task = task
            elif task.priority == best_task.priority:
                if task.estimated_duration < best_task.estimated_duration:
                    best_task = task
        return best_task
