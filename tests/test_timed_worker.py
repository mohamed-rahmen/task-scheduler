import timed_worker

from timed_worker import TimedWorker
from task import Task
from task_status import TaskStatus


def test_worker_timing(monkeypatch) -> None:
    clock = iter([10.0, 12.0, 15.0])

    monkeypatch.setattr(
        timed_worker, "perf_counter",
        lambda: next(clock)
    )

    worker = TimedWorker()
    task = Task("A", 1, 1, lambda: None)

    worker.begin_measurement()
    worker.execute(task)

    assert task.status == TaskStatus.COMPLETED
    assert worker.average_waiting_time == 2.0
    assert worker.average_completion_time == 5.0