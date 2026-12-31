from task import Task
from scheduling_strategy import SchedulingStrategy
from exceptions import DuplicateTaskError, InvalidTaskStateError
from task_status import TaskStatus
from worker import Worker
from threading import Lock
from concurrent.futures import ThreadPoolExecutor, as_completed
from concurrent.futures import ProcessPoolExecutor, Future
from task_execution_result import TaskExecutionResult
from worker import execute_task
from concurrent.futures import wait, FIRST_COMPLETED
from concurrent.futures.process import BrokenProcessPool
from multiprocessing import get_context


class TaskScheduler:
    def __init__(self, strategy: SchedulingStrategy, worker: Worker) -> None:
        self._strategy = strategy
        self._worker = worker
        self._tasks: list[Task] = []
        self._lock = Lock()

    def add_task(self, task: Task) -> None:
        with self._lock:
            if task.status != TaskStatus.PENDING:
                raise InvalidTaskStateError
            for existing_task in self._tasks:
                if existing_task.task_id == task.task_id:
                    raise DuplicateTaskError
            self._tasks.append(task)

    def _take_next_task(self) -> Task | None:
        with self._lock:
            task = self._strategy.select_task(self._tasks)
            if task is None:
                return None
            self._tasks.remove(task)
            return task

    def run_next(self) -> Task | None:
        task = self._take_next_task()
        if task is None:
            return None
        self._worker.execute(task)
        return task

    def run_all(self) -> list[Task]:
        executed_tasks: list[Task] = []
        while True:
            task = self.run_next()
            if task is None:
                break
            executed_tasks.append(task)
        return executed_tasks

    def run_concurrent(self, num_workers: int) -> list[Task]:
        if num_workers <= 0:
            raise ValueError("Number of workers must be positive")
        executed_tasks: list[Task] = []

        with ThreadPoolExecutor(max_workers=num_workers) as executor:
            futures = []
            for _ in range(num_workers):
                futures.append(executor.submit(self.run_all))
            for future in as_completed(futures):
                executed_tasks.extend(future.result())
        return executed_tasks

    def _submit_next_task(self, executor: ProcessPoolExecutor) -> tuple[Future[TaskExecutionResult], Task] | None:
        task = self._take_next_task()
        if task is None:
            return None
        task_copy = Task(
            task.task_id,
            task.estimated_duration,
            task.priority,
            task.function,
            task.workload_type,
            task.operation_key
        )
        task.start()
        try:
            future = executor.submit(execute_task, task_copy)
        except Exception:
            task.fail_execution()
            raise
        return future, task

    def run_parallel(self, num_workers: int) -> list[Task]:
        if num_workers <= 0:
            raise ValueError("Number of workers must be positive")
        executed_tasks: list[Task] = []
        with ProcessPoolExecutor(
                max_workers=num_workers,
                mp_context=get_context("spawn")
        ) as executor:
            in_flight: dict[Future[TaskExecutionResult], Task] = {}
            try:
                for _ in range(num_workers):
                    submission = self._submit_next_task(executor)
                    if submission is None:
                        break
                    future, task = submission
                    in_flight[future] = task
                while in_flight:
                    done, _ = wait(in_flight, return_when=FIRST_COMPLETED)
                    for future in done:
                        task = in_flight[future]
                        try:
                            result = future.result()
                        except BrokenProcessPool:
                            raise
                        except Exception:
                            task.fail_execution()
                        else:
                            task.apply_execution_result(result)
                        del in_flight[future]
                        executed_tasks.append(task)
                        submission = self._submit_next_task(executor)
                        if submission is not None:
                            new_future, new_task = submission
                            in_flight[new_future] = new_task
            except Exception:
                for task in in_flight.values():
                    if task.status == TaskStatus.RUNNING:
                        task.fail_execution()
                raise
        return executed_tasks

    @property
    def pending_count(self) -> int:
        with self._lock:
            return len(self._tasks)
