from PIL import Image

import api.job_service as job_service_module
from api.job_service import JobService
from api.job_store import JobStore
from api.job import JobStatus
from worker import Worker


def test_execute_job(tmp_path):
    store = JobStore()
    service = JobService(store)

    source = tmp_path / "image.png"
    output_dir = tmp_path / "output"

    Image.new("RGB", (100, 100), "red").save(source)

    job = store.create(1)

    result = service.execute(
        job.job_id,
        [source],
        output_dir,
        []
    )

    assert result.status == JobStatus.COMPLETED
    assert result.completed_images == 1
    assert result.failed_images == 0
    assert result.duration >= 0

    outputs = list(output_dir.glob("*.webp"))

    assert len(outputs) == 1

    with Image.open(outputs[0]) as image:
        assert image.format == "WEBP"

    assert store.get(job.job_id) == result


def test_execute_job_partial_failure(tmp_path, monkeypatch):
    store = JobStore()
    service = JobService(store)

    source = tmp_path / "image.png"

    Image.new("RGB", (100, 100), "red").save(source)

    job = store.create(2)

    def failing_executor(tasks, *args, **kwargs):
        Worker().execute(tasks[0])
        raise RuntimeError("System error")

    monkeypatch.setattr(
        job_service_module,
        "run_batched_adaptive",
        failing_executor
    )

    result = service.execute(
        job.job_id,
        [source, source],
        tmp_path / "output",
        []
    )

    assert result.status == JobStatus.FAILED
    assert result.completed_images == 1
    assert result.failed_images == 0
    assert result.error == "Job execution failed"


def test_execute_claimed_job(tmp_path):
    store = JobStore()
    service = JobService(store)

    source = tmp_path / "image.png"

    Image.new("RGB", (100, 100)).save(source)

    job = store.create(1)

    store.start(job.job_id)

    result = service.execute(
        job.job_id,
        [source],
        tmp_path / "output",
        [],
        already_claimed=True
    )

    assert result.status == JobStatus.COMPLETED
    assert result.completed_images == 1
    assert result.failed_images == 0