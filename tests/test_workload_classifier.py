from task import Task
from workload_type import WorkloadType
from workload_classifier import WorkloadClassifier


def example_work() -> None:
    pass


def test_registered_function() -> None:

    classifier = WorkloadClassifier()

    classifier.register(
        example_work, WorkloadType.CPU_BOUND
    )

    task = Task("A", 5, 1, example_work)

    assert classifier.classify(task) == WorkloadType.CPU_BOUND


def test_unknown_function() -> None:

    classifier = WorkloadClassifier()

    task = Task("A", 5, 1, example_work)

    assert classifier.classify(task) == WorkloadType.UNKNOWN


def test_explicit_workload_priority() -> None:

    classifier = WorkloadClassifier()

    classifier.register(
        example_work, WorkloadType.CPU_BOUND
    )

    task = Task("A", 5, 1, example_work, WorkloadType.IO_BOUND)

    assert classifier.classify(task) == WorkloadType.IO_BOUND