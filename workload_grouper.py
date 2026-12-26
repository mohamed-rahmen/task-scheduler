from task import Task
from workload_type import WorkloadType
from workload_classifier import WorkloadClassifier


def group_tasks_by_workload(
        tasks: list[Task],
        classifier: WorkloadClassifier | None = None
) -> dict[WorkloadType, list[Task]]:
    groups = {
        WorkloadType.CPU_BOUND: [],
        WorkloadType.IO_BOUND: [],
        WorkloadType.UNKNOWN: []
    }
    for task in tasks:
        if classifier is not None:
            workload_type = classifier.classify(task)
        else:
            workload_type = task.workload_type

        groups[workload_type].append(task)

    return groups
