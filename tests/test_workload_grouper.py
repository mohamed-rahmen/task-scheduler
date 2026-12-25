from task import Task
from workload_type import WorkloadType
from workload_grouper import group_tasks_by_workload


def test_group_tasks_by_workload() -> None:
    a = Task("A", 5, 1, lambda: None, WorkloadType.CPU_BOUND)
    b = Task("B", 5, 1, lambda: None, WorkloadType.IO_BOUND)
    c = Task("C", 5, 1, lambda: None, WorkloadType.CPU_BOUND)
    d = Task("D", 5, 1, lambda: None)

    groups = group_tasks_by_workload([a, b, c, d])

    assert groups[WorkloadType.CPU_BOUND] == [a, c]
    assert groups[WorkloadType.IO_BOUND] == [b]
    assert groups[WorkloadType.UNKNOWN] == [d]


def test_group_empty_tasks() -> None:
    groups = group_tasks_by_workload([])

    assert groups[WorkloadType.CPU_BOUND] == []
    assert groups[WorkloadType.IO_BOUND] == []
    assert groups[WorkloadType.UNKNOWN] == []


def test_group_preserves_original_tasks() -> None:
    task = Task("A", 5, 1, lambda: None)
    tasks = [task]

    groups = group_tasks_by_workload(tasks)

    assert tasks == [task]
    assert groups[WorkloadType.UNKNOWN][0] is task