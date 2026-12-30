import pytest

from api.job_store import JobStore
from api.job import JobStatus


def test_create_job() -> None:
    store = JobStore()

    job = store.create(32)

    assert job.total_images == 32
    assert job.status == JobStatus.PENDING
    assert store.get(job.job_id) == job


def test_unique_job_ids() -> None:
    store = JobStore()

    job1 = store.create(32)
    job2 = store.create(32)

    assert job1.job_id != job2.job_id


def test_missing_job() -> None:
    store = JobStore()

    assert store.get("unknown") is None


def test_invalid_image_count() -> None:
    store = JobStore()

    with pytest.raises(ValueError):
        store.create(0)


def test_start_job() -> None:
    store = JobStore()
    job = store.create(10)

    updated = store.start(job.job_id)

    assert updated.status == JobStatus.RUNNING
    assert store.get(job.job_id) == updated
    assert job.status == JobStatus.PENDING


@pytest.mark.parametrize("completed, failed, expected", [
    (10, 0, JobStatus.COMPLETED),
    (8, 2, JobStatus.FAILED)
])
def test_finish_job(completed, failed, expected) -> None:
    store = JobStore()
    job = store.create(10)

    store.start(job.job_id)

    updated = store.finish(
        job.job_id, completed, failed, 3.0
    )

    assert updated.status == expected
    assert updated.completed_images == completed
    assert updated.failed_images == failed
    assert updated.duration == 3.0


def test_finish_job_count_mismatch() -> None:
    store = JobStore()
    job = store.create(10)

    store.start(job.job_id)

    with pytest.raises(ValueError):
        store.finish(job.job_id, 8, 1, 3.0)

    assert store.get(job.job_id).status == JobStatus.RUNNING


def test_fail_pending_job():
    store = JobStore()
    job = store.create(10)

    failed_job = store.fail(job.job_id, "System error")

    assert failed_job.status == JobStatus.FAILED
    assert failed_job.error == "System error"
    assert store.get(job.job_id) == failed_job


def test_fail_running_job():
    store = JobStore()
    job = store.create(10)

    store.start(job.job_id)
    failed_job = store.fail(job.job_id, "Execution error")

    assert failed_job.status == JobStatus.FAILED
    assert failed_job.error == "Execution error"


def test_cannot_fail_completed_job():
    store = JobStore()
    job = store.create(10)

    store.start(job.job_id)
    store.finish(job.job_id, 10, 0, 2.0)

    with pytest.raises(ValueError):
        store.fail(job.job_id, "System error")


def test_list_jobs():
    store = JobStore()

    first = store.create(10)
    second = store.create(20)

    assert store.list_jobs() == [first, second]


def test_list_empty_jobs():
    store = JobStore()

    assert store.list_jobs() == []


def test_fail_job_with_partial_results():
    store = JobStore()
    job = store.create(32)

    store.start(job.job_id)

    failed_job = store.fail(
        job.job_id,
        "System error",
        completed_images=20,
        failed_images=2,
        duration=3.5
    )

    assert failed_job.status == JobStatus.FAILED
    assert failed_job.completed_images == 20
    assert failed_job.failed_images == 2
    assert failed_job.duration == 3.5
    assert store.get(job.job_id) == failed_job


@pytest.mark.parametrize("completed, failed", [
    (-1, 0),
    (0, -1),
    (20, 13)
])
def test_fail_job_invalid_counts(completed, failed):
    store = JobStore()
    job = store.create(32)

    store.start(job.job_id)

    with pytest.raises(ValueError):
        store.fail(
            job.job_id,
            "System error",
            completed_images=completed,
            failed_images=failed
        )

    assert store.get(job.job_id).status == JobStatus.RUNNING
