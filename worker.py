from task import Task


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
