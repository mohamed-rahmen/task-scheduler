from task import Task
from scheduling_strategy import SchedulingStrategy
from exceptions import DuplicateTaskError, InvalidTaskStateError
from task_status import TaskStatus


class TaskScheduler:
    def __init__(self, strategy: SchedulingStrategy) -> None:
        self._strategy = strategy
        self._tasks: list[Task] = []

    def add_task(self, task: Task) -> None:
        if task.status != TaskStatus.PENDING:
            raise InvalidTaskStateError
        for _task in self._tasks:
            if _task.task_id == task.task_id:
                raise DuplicateTaskError
        self._tasks.append(task)

    def _take_next_task(self) -> Task | None:
        task = self._strategy.select_task(self._tasks)
        if task is None:
            return None
        self._tasks.remove(task)
        return task

    def run_next(self) -> Task | None:
        task = self._take_next_task()
        if task is None:
            return None
        task.start()
        try:
            task.function()
        except Exception:
            task.fail()
        else:
            task.complete()
        return task

    def run_all(self) -> list[Task]:
        executed_tasks: list[Task] = []
        while True:
            task = self.run_next()
            if task is None:
                break
            executed_tasks.append(task)
        return executed_tasks


