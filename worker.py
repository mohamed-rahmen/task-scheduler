from task import Task
from task_execution_result import TaskExecutionResult

class Worker:

    def execute(self, task: Task) ->  None:
        task.start()
        try:
            task.function()
        except Exception:
            task.fail()
        else:
            task.complete()
        # return task

def execute_task(task: Task) -> TaskExecutionResult:
    worker = Worker()
    worker.execute(task)

    duration = task.actual_duration

    if duration is None:
        raise RuntimeError("Task duration is missing")

    return TaskExecutionResult(
        task.task_id,
        task.status,
        duration
    )