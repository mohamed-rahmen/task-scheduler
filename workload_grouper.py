from task import Task
from workload_type import WorkloadType


def group_tasks_by_workload(
        tasks: list[Task]
) -> dict[WorkloadType, list[Task]]:

    groups = {
        WorkloadType.CPU_BOUND: [],
        WorkloadType.IO_BOUND: [],
        WorkloadType.UNKNOWN: []
    }

    for task in tasks:
        groups[task.workload_type].append(task)

    return groups