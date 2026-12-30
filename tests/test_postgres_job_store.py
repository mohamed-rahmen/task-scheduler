import os
from uuid import uuid4

import pytest
from psycopg import sql

from api.database import get_connection, initialize_database
from api.postgres_job_store import PostgresJobStore
from api.job import JobStatus
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from io import BytesIO
from PIL import Image
from fastapi.testclient import TestClient

import api.main as api_main
from api.job_service import JobService


@pytest.fixture
def postgres_store():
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

        yield PostgresJobStore(connect)

    finally:
        with get_connection("taskflow_test") as connection:
            connection.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(
                    sql.Identifier(schema_name)
                )
            )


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
