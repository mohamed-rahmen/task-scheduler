import os
from uuid import uuid4

import pytest
from psycopg import sql
from api.job_worker import JobWorker
from api.database import get_connection, initialize_database
from api.postgres_job_store import PostgresJobStore
from api.job import JobStatus
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from io import BytesIO
from PIL import Image
from fastapi.testclient import TestClient
from zipfile import ZipFile
import api.main as api_main
from api.job_service import JobService
from api.postgres_job_queue import PostgresJobQueue
import boto3
from moto import mock_aws


@pytest.fixture
def postgres_connection_factory():
    if os.getenv("TASKFLOW_RUN_DB_TESTS") != "1":
        pytest.skip("PostgreSQL integration tests are disabled")

    schema_name = "test_" + uuid4().hex

    with get_connection("taskflow_test") as connection:
        connection.execute(
            sql.SQL("CREATE SCHEMA {}").format(
                sql.Identifier(schema_name)
            )
        )

    def connect():
        connection = get_connection("taskflow_test")

        connection.execute(
            sql.SQL("SET search_path TO {}").format(
                sql.Identifier(schema_name)
            )
        )

        return connection

    try:
        initialize_database(connect)

        yield connect

    finally:
        with get_connection("taskflow_test") as connection:
            connection.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(
                    sql.Identifier(schema_name)
                )
            )


@pytest.fixture
def postgres_store(postgres_connection_factory):
    return PostgresJobStore(postgres_connection_factory)


@pytest.fixture
def postgres_queue(postgres_connection_factory):
    return PostgresJobQueue(postgres_connection_factory)


def test_create_postgres_job(postgres_store):
    job = postgres_store.create(32)

    assert job.total_images == 32
    assert job.status == JobStatus.PENDING
    assert postgres_store.get(job.job_id) == job


def test_get_missing_postgres_job(postgres_store):
    assert postgres_store.get("unknown") is None


def test_list_postgres_jobs(postgres_store):
    first = postgres_store.create(10)
    second = postgres_store.create(20)

    assert postgres_store.list_jobs() == [first, second]


def test_create_invalid_postgres_job(postgres_store):
    with pytest.raises(ValueError):
        postgres_store.create(0)


@pytest.mark.parametrize("completed, failed, expected", [
    (10, 0, JobStatus.COMPLETED),
    (8, 2, JobStatus.FAILED)
])
def test_finish_postgres_job(
        postgres_store, completed, failed, expected
):
    job = postgres_store.create(10)

    started = postgres_store.start(job.job_id)

    assert started.status == JobStatus.RUNNING

    finished = postgres_store.finish(
        job.job_id, completed, failed, 2.5
    )

    assert finished.status == expected
    assert finished.duration == 2.5
    assert postgres_store.get(job.job_id) == finished


def test_fail_postgres_job(postgres_store):
    job = postgres_store.create(10)

    postgres_store.start(job.job_id)

    failed = postgres_store.fail(
        job.job_id,
        "System error",
        completed_images=5,
        failed_images=1
    )

    assert failed.status == JobStatus.FAILED
    assert failed.completed_images == 5
    assert failed.failed_images == 1
    assert failed.error == "System error"


def test_postgres_invalid_finish(postgres_store):
    job = postgres_store.create(10)

    postgres_store.start(job.job_id)

    with pytest.raises(ValueError):
        postgres_store.finish(job.job_id, 5, 2, 1.0)

    assert postgres_store.get(job.job_id).status == JobStatus.RUNNING


def test_postgres_cannot_start_twice(postgres_store):
    job = postgres_store.create(10)

    postgres_store.start(job.job_id)

    with pytest.raises(ValueError):
        postgres_store.start(job.job_id)


def test_postgres_concurrent_start(postgres_store):
    job = postgres_store.create(10)

    barrier = Barrier(2)

    def try_start(_):
        barrier.wait(timeout=5)

        try:
            postgres_store.start(job.job_id)
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(try_start, range(2)))

    assert sorted(results) == [False, True]

    assert postgres_store.get(job.job_id).status == JobStatus.RUNNING


def test_api_with_postgres(postgres_store, tmp_path, monkeypatch):
    client = TestClient(api_main.app)

    monkeypatch.setattr(api_main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(api_main, "job_store", postgres_store)
    monkeypatch.setattr(
        api_main,
        "job_service",
        JobService(postgres_store)
    )

    buffer = BytesIO()
    Image.new("RGB", (100, 100)).save(buffer, format="PNG")

    response = client.post(
        "/jobs/images",
        files=[
            ("files", ("image.png", buffer.getvalue(), "image/png"))
        ]
    )

    assert response.status_code == 202

    job_id = response.json()["job_id"]

    job = postgres_store.get(job_id)

    assert job.status == JobStatus.COMPLETED
    assert job.completed_images == 1

    download = client.get("/jobs/" + job_id + "/download")

    assert download.status_code == 200


def test_enqueue_job(postgres_queue, postgres_store):
    job = postgres_queue.enqueue(["image.png"])

    assert job.status == JobStatus.PENDING
    assert job.total_images == 1
    assert postgres_store.get(job.job_id) == job


def test_claim_empty_queue(postgres_queue):
    assert postgres_queue.claim("worker-1") is None


def test_claim_job(postgres_queue, postgres_store):
    job = postgres_queue.enqueue(["image.png"])

    request = postgres_queue.claim("worker-1")

    assert request.job_id == job.job_id
    assert request.claimed_by == "worker-1"
    assert request.source_paths == ("image.png",)
    assert postgres_store.get(job.job_id).status == JobStatus.RUNNING


def test_claim_fifo(postgres_queue):
    first = postgres_queue.enqueue(["first.png"])
    second = postgres_queue.enqueue(["second.png"])

    assert postgres_queue.claim("worker-1").job_id == first.job_id
    assert postgres_queue.claim("worker-2").job_id == second.job_id


def test_concurrent_claim(postgres_queue):
    job = postgres_queue.enqueue(["image.png"])

    barrier = Barrier(2)

    def claim(worker_id):
        barrier.wait(timeout=5)
        return postgres_queue.claim(worker_id)

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(
            executor.map(claim, ["worker-1", "worker-2"])
        )

    claimed = [
        result for result in results
        if result is not None
    ]

    assert len(claimed) == 1
    assert claimed[0].job_id == job.job_id


def test_worker_executes_job(
        postgres_queue, postgres_store, tmp_path
):
    input_dir = tmp_path / "image_data" / "input"
    input_dir.mkdir(parents=True)

    source = input_dir / "test.png"
    Image.new("RGB", (100, 100)).save(source)

    job = postgres_queue.enqueue([
        source.relative_to(tmp_path).as_posix()
    ])

    worker = JobWorker(
        "worker-1",
        postgres_queue,
        postgres_store,
        tmp_path
    )

    result = worker.run_once()

    assert result.status == JobStatus.COMPLETED
    assert result.completed_images == 1
    assert postgres_store.get(job.job_id) == result

    result_token = postgres_store.get_result_token(job.job_id)

    assert result_token is not None

    output_dir = (
            tmp_path / "image_data" / "output"
            / job.job_id / result_token
    )

    assert len(list(output_dir.glob("*.webp"))) == 1
    assert source.exists()
    assert worker.run_once() is None


def test_worker_cleans_uploaded_files(
        postgres_queue, postgres_store, tmp_path
):
    input_dir = tmp_path / "image_data" / "uploads" / "test-upload"
    input_dir.mkdir(parents=True)

    source = input_dir / "test.png"
    Image.new("RGB", (100, 100)).save(source)

    job = postgres_queue.enqueue(
        [source.relative_to(tmp_path).as_posix()],
        cleanup_input_dir=input_dir.relative_to(tmp_path).as_posix()
    )

    worker = JobWorker(
        "worker-1",
        postgres_queue,
        postgres_store,
        tmp_path
    )

    result = worker.run_once()

    assert result.status == JobStatus.COMPLETED
    assert result.job_id == job.job_id
    assert not input_dir.exists()


def test_worker_rejects_invalid_path(
        postgres_queue, postgres_store, tmp_path
):
    job = postgres_queue.enqueue(["../outside.png"])

    worker = JobWorker(
        "worker-1",
        postgres_queue,
        postgres_store,
        tmp_path
    )

    result = worker.run_once()

    assert result.status == JobStatus.FAILED
    assert result.completed_images == 0
    assert postgres_store.get(job.job_id) == result


def test_api_queue_workflow(
        postgres_queue,
        postgres_store,
        tmp_path,
        monkeypatch
):
    client = TestClient(api_main.app)

    monkeypatch.setattr(api_main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(api_main, "job_store", postgres_store)
    monkeypatch.setattr(api_main, "job_queue", postgres_queue)

    buffer = BytesIO()
    Image.new("RGB", (100, 100)).save(buffer, format="PNG")

    response = client.post(
        "/jobs/images",
        files=[
            ("files", ("image.png", buffer.getvalue(), "image/png"))
        ]
    )

    assert response.status_code == 202

    job_id = response.json()["job_id"]

    assert postgres_store.get(job_id).status == JobStatus.PENDING

    worker = JobWorker(
        "worker-1",
        postgres_queue,
        postgres_store,
        tmp_path
    )

    result = worker.run_once()

    assert result.job_id == job_id
    assert result.status == JobStatus.COMPLETED
    assert result.completed_images == 1

    response = client.get("/jobs/" + job_id)

    assert response.json()["status"] == "completed"

    download = client.get("/jobs/" + job_id + "/download")

    assert download.status_code == 200

    uploads_dir = tmp_path / "image_data" / "uploads"

    assert list(uploads_dir.iterdir()) == []


def test_claim_lease(postgres_queue, postgres_connection_factory):
    job = postgres_queue.enqueue(["image.png"])

    request = postgres_queue.claim("worker-1")

    assert request.claim_token
    assert request.attempt_count == 1
    assert request.max_attempts == 3

    with postgres_connection_factory() as connection:
        before = connection.execute(
            "SELECT lease_until FROM job_requests WHERE job_id = %s",
            (job.job_id,)
        ).fetchone()[0]

    assert postgres_queue.renew_lease(
        job.job_id,
        request.claim_token,
        lease_seconds=60
    )

    with postgres_connection_factory() as connection:
        after = connection.execute(
            "SELECT lease_until FROM job_requests WHERE job_id = %s",
            (job.job_id,)
        ).fetchone()[0]

    assert after > before


def test_renew_lease_wrong_token(postgres_queue):
    job = postgres_queue.enqueue(["image.png"])

    postgres_queue.claim("worker-1")

    assert not postgres_queue.renew_lease(
        job.job_id,
        "wrong-token"
    )


def test_renew_expired_lease(
        postgres_queue, postgres_connection_factory
):
    job = postgres_queue.enqueue(["image.png"])

    request = postgres_queue.claim("worker-1")

    with postgres_connection_factory() as connection:
        connection.execute(
            """
            UPDATE job_requests
            SET lease_until = clock_timestamp() - INTERVAL '1 second'
            WHERE job_id = %s
            """,
            (job.job_id,)
        )

    assert not postgres_queue.renew_lease(
        job.job_id,
        request.claim_token
    )


def test_finish_valid_claim(postgres_queue, postgres_store):
    job = postgres_queue.enqueue(["image.png"])

    request = postgres_queue.claim("worker-1")

    result = postgres_queue.finish_claim(
        job.job_id, request.claim_token, 1, 0, 2.0
    )

    assert result.status == JobStatus.COMPLETED
    assert postgres_store.get(job.job_id) == result


def test_finish_wrong_claim(postgres_queue, postgres_store):
    job = postgres_queue.enqueue(["image.png"])

    postgres_queue.claim("worker-1")

    result = postgres_queue.finish_claim(
        job.job_id, "wrong-token", 1, 0, 2.0
    )

    assert result is None
    assert postgres_store.get(job.job_id).status == JobStatus.RUNNING


def test_finish_expired_claim(
        postgres_queue, postgres_store, postgres_connection_factory
):
    job = postgres_queue.enqueue(["image.png"])

    request = postgres_queue.claim("worker-1")

    with postgres_connection_factory() as connection:
        connection.execute(
            """
            UPDATE job_requests
            SET lease_until = clock_timestamp() - INTERVAL '1 second'
            WHERE job_id = %s
            """,
            (job.job_id,)
        )

    result = postgres_queue.finish_claim(
        job.job_id, request.claim_token, 1, 0, 2.0
    )

    assert result is None
    assert postgres_store.get(job.job_id).status == JobStatus.RUNNING


def test_finish_claim_twice(postgres_queue):
    job = postgres_queue.enqueue(["image.png"])

    request = postgres_queue.claim("worker-1")

    first = postgres_queue.finish_claim(
        job.job_id, request.claim_token, 1, 0, 2.0
    )

    second = postgres_queue.finish_claim(
        job.job_id, request.claim_token, 1, 0, 5.0
    )

    assert first.status == JobStatus.COMPLETED
    assert second is None


def expire_lease(connection_factory, job_id):
    with connection_factory() as connection:
        connection.execute(
            """
            UPDATE job_requests
            SET lease_until = clock_timestamp() - INTERVAL '1 second'
            WHERE job_id = %s
            """,
            (job_id,)
        )


def test_recover_and_retry(
        postgres_queue, postgres_store, postgres_connection_factory
):
    job = postgres_queue.enqueue(["image.png"])

    first = postgres_queue.claim("worker-1")

    expire_lease(postgres_connection_factory, job.job_id)

    assert postgres_queue.recover_expired_jobs() == 1
    assert postgres_store.get(job.job_id).status == JobStatus.PENDING

    second = postgres_queue.claim("worker-2")

    assert second.job_id == job.job_id
    assert second.attempt_count == 2
    assert second.claim_token != first.claim_token

    assert postgres_queue.finish_claim(
        job.job_id, first.claim_token, 1, 0, 1.0
    ) is None

    result = postgres_queue.finish_claim(
        job.job_id, second.claim_token, 1, 0, 1.0
    )

    assert result.status == JobStatus.COMPLETED


def test_recovery_max_attempts(
        postgres_queue, postgres_store, postgres_connection_factory
):
    job = postgres_queue.enqueue(["image.png"])

    for attempt in range(1, 4):
        request = postgres_queue.claim("worker-1")

        assert request.attempt_count == attempt

        expire_lease(postgres_connection_factory, job.job_id)

        assert postgres_queue.recover_expired_jobs() == 1

    result = postgres_store.get(job.job_id)

    assert result.status == JobStatus.FAILED
    assert result.error == "Maximum attempts reached"
    assert postgres_queue.claim("worker-2") is None


def test_recovery_ignores_active_lease(
        postgres_queue, postgres_store
):
    job = postgres_queue.enqueue(["image.png"])

    postgres_queue.claim("worker-1")

    assert postgres_queue.recover_expired_jobs() == 0
    assert postgres_store.get(job.job_id).status == JobStatus.RUNNING


def test_worker_retry_after_lease_loss(
        postgres_queue,
        postgres_store,
        postgres_connection_factory,
        tmp_path,
        monkeypatch
):
    input_dir = tmp_path / "image_data" / "uploads" / "test-upload"
    input_dir.mkdir(parents=True)

    source = input_dir / "image.png"
    Image.new("RGB", (100, 100)).save(source)

    job = postgres_queue.enqueue(
        [source.relative_to(tmp_path).as_posix()],
        cleanup_input_dir=input_dir.relative_to(tmp_path).as_posix()
    )

    original_process = JobService.process

    def expired_process(self, job, sources, output_dir, results):
        outcome = original_process(
            self, job, sources, output_dir, results
        )

        expire_lease(postgres_connection_factory, job.job_id)

        return outcome

    monkeypatch.setattr(JobService, "process", expired_process)

    first_worker = JobWorker(
        "worker-1", postgres_queue, postgres_store, tmp_path
    )

    assert first_worker.run_once() is None
    assert source.exists()
    assert postgres_store.get_result_token(job.job_id) is None

    assert postgres_queue.recover_expired_jobs() == 1

    monkeypatch.setattr(JobService, "process", original_process)

    second_worker = JobWorker(
        "worker-2", postgres_queue, postgres_store, tmp_path
    )

    result = second_worker.run_once()

    assert result.status == JobStatus.COMPLETED
    assert result.completed_images == 1
    assert not input_dir.exists()

    output_root = tmp_path / "image_data" / "output" / job.job_id

    token = postgres_store.get_result_token(job.job_id)

    assert token is not None
    assert len(list(output_root.iterdir())) == 2
    assert len(list((output_root / token).glob("*.webp"))) == 1


def test_shared_storage_workflow(
        postgres_queue,
        postgres_store,
        tmp_path,
        monkeypatch
):
    api_root = tmp_path / "api"
    worker_root = tmp_path / "worker"
    shared_root = tmp_path / "shared"

    api_root.mkdir()
    worker_root.mkdir()

    monkeypatch.setenv("TASKFLOW_FILE_STORAGE", "local")
    monkeypatch.setenv(
        "TASKFLOW_STORAGE_ROOT",
        str(shared_root)
    )

    monkeypatch.setattr(api_main, "PROJECT_ROOT", api_root)
    monkeypatch.setattr(api_main, "job_store", postgres_store)
    monkeypatch.setattr(api_main, "job_queue", postgres_queue)

    client = TestClient(api_main.app)

    buffer = BytesIO()
    Image.new("RGB", (100, 100)).save(buffer, format="PNG")

    response = client.post(
        "/jobs/images",
        files=[
            ("files", ("first.png", buffer.getvalue(), "image/png")),
            ("files", ("second.png", buffer.getvalue(), "image/png"))
        ]
    )

    assert response.status_code == 202

    job_id = response.json()["job_id"]

    assert postgres_store.get(job_id).status == JobStatus.PENDING

    uploads_dir = shared_root / "image_data" / "uploads"

    assert len(list(uploads_dir.iterdir())) == 1

    assert not (api_root / "image_data").exists()

    worker = JobWorker(
        "remote-worker",
        postgres_queue,
        postgres_store,
        worker_root
    )

    result = worker.run_once()

    assert result.job_id == job_id
    assert result.status == JobStatus.COMPLETED
    assert result.completed_images == 2

    result_token = postgres_store.get_result_token(job_id)

    output_dir = (
            shared_root / "image_data" / "output"
            / job_id / result_token
    )

    assert len(list(output_dir.glob("*.webp"))) == 2

    assert not (worker_root / "image_data").exists()

    assert list(uploads_dir.iterdir()) == []

    download = client.get("/jobs/" + job_id + "/download")

    assert download.status_code == 200

    with ZipFile(BytesIO(download.content)) as archive:
        assert len(archive.namelist()) == 2

        for name in archive.namelist():
            with Image.open(BytesIO(archive.read(name))) as image:
                assert image.format == "WEBP"
                image.load()


def test_s3_storage_workflow(
        postgres_queue,
        postgres_store,
        tmp_path,
        monkeypatch
):
    api_root = tmp_path / "api"
    worker_root = tmp_path / "worker"

    api_root.mkdir()
    worker_root.mkdir()

    bucket = "taskflow-integration-test"

    monkeypatch.setenv("TASKFLOW_FILE_STORAGE", "s3")
    monkeypatch.setenv("TASKFLOW_S3_BUCKET", bucket)
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")

    monkeypatch.setattr(api_main, "PROJECT_ROOT", api_root)
    monkeypatch.setattr(api_main, "job_store", postgres_store)
    monkeypatch.setattr(api_main, "job_queue", postgres_queue)

    with mock_aws():
        s3 = boto3.client("s3")
        s3.create_bucket(Bucket=bucket)

        client = TestClient(api_main.app)

        buffer = BytesIO()
        Image.new("RGB", (100, 100)).save(buffer, format="PNG")

        response = client.post(
            "/jobs/images",
            files=[
                ("files", ("first.png", buffer.getvalue(), "image/png")),
                ("files", ("second.png", buffer.getvalue(), "image/png"))
            ]
        )

        assert response.status_code == 202

        job_id = response.json()["job_id"]

        assert postgres_store.get(job_id).status == JobStatus.PENDING

        uploads = s3.list_objects_v2(
            Bucket=bucket,
            Prefix="image_data/uploads/"
        )

        assert uploads["KeyCount"] == 2
        assert not (api_root / "image_data").exists()

        worker = JobWorker(
            "s3-worker",
            postgres_queue,
            postgres_store,
            worker_root
        )

        result = worker.run_once()

        assert result.job_id == job_id
        assert result.status == JobStatus.COMPLETED
        assert result.completed_images == 2

        result_token = postgres_store.get_result_token(job_id)
        assert result_token is not None

        outputs = s3.list_objects_v2(
            Bucket=bucket,
            Prefix=f"image_data/output/{job_id}/{result_token}/"
        )

        assert outputs["KeyCount"] == 2

        uploads = s3.list_objects_v2(
            Bucket=bucket,
            Prefix="image_data/uploads/"
        )

        assert uploads["KeyCount"] == 0
        assert not (worker_root / "image_data").exists()

        download = client.get("/jobs/" + job_id + "/download")

        assert download.status_code == 200

        with ZipFile(BytesIO(download.content)) as archive:
            assert len(archive.namelist()) == 2

            for name in archive.namelist():
                with Image.open(BytesIO(archive.read(name))) as image:
                    assert image.format == "WEBP"
                    image.load()
