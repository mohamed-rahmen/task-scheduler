from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from api.demo_session import COOKIE, DemoSession
from api.demo_store import DemoBusy, DemoStore
from api.local_storage import LocalFileStorage
from api.postgres_job_queue import PostgresJobQueue
from api.postgres_job_store import PostgresJobStore
from api.job_worker import JobWorker
from api.public_demo import create_app, MAX_FILE

# Reuse the existing isolated PostgreSQL schema fixture.
from test_postgres_job_store import postgres_connection_factory

SECRET = "test-only-demo-secret-not-for-production"
WRITE = {"X-TaskFlow-Demo": "1"}


def new_client(app):
    client = TestClient(app, base_url="https://demo.example")
    response = client.get("/jobs")
    assert response.status_code == 200
    assert response.json() == []
    assert response.headers["cache-control"] == "no-store"
    return client


def png(size=(100, 100)):
    buffer = BytesIO()
    Image.new("RGB", size).save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture
def demo(postgres_connection_factory, tmp_path):
    store = DemoStore(postgres_connection_factory)
    app = create_app(secret=SECRET, store=store, storage_root=tmp_path)
    return app, store, tmp_path


def test_session_signatures_and_expiry(monkeypatch):
    import api.demo_session as sessions
    session = DemoSession(SECRET)
    token = session.create()
    assert session.owner(token)
    assert session.owner(token) == session.owner(token)
    assert session.owner(session.create()) != session.owner(token)
    assert session.owner(token[:-1] + ("1" if token[-1] == "0" else "0")) is None
    assert DemoSession("different-secret-for-testing-123456").owner(token) is None
    issued = int(token.split(".")[1])
    monkeypatch.setattr(sessions.time, "time", lambda: issued + 86401)
    assert session.owner(token) is None
    with pytest.raises(ValueError):
        DemoSession("short")


def test_public_demo_sessions_and_real_worker(demo, postgres_connection_factory):
    app, store, root = demo
    with new_client(app) as alice, new_client(app) as bob:
        # The lifespan cleanup loop is also started when entering the clients.
        unauthenticated = TestClient(app, base_url="https://demo.example")
        assert unauthenticated.post("/jobs/demo", headers=WRITE).status_code == 403
        assert alice.post("/jobs/demo").status_code == 403
        assert alice.get("/openapi.json").status_code == 404
        cookie = alice.cookies.get(COOKIE)
        assert cookie
        cookie_response = unauthenticated.get("/jobs")
        set_cookie = cookie_response.headers["set-cookie"].lower()
        for option in ("secure", "httponly", "samesite=strict", "path=/"):
            assert option in set_cookie

        # Seed a normal, unowned local job: public sessions must never see it.
        old_job = PostgresJobStore(postgres_connection_factory).create(1)
        created = alice.post("/jobs/demo", headers=WRITE)
        assert created.status_code == 202, created.text
        job = created.json()
        job_id = job["job_id"]
        assert job["total_images"] == 3
        assert alice.get("/jobs").json() == [job]
        assert bob.get("/jobs").json() == []
        assert bob.get(f"/jobs/{job_id}").status_code == 404
        assert bob.get(f"/jobs/{job_id}/download").status_code == 404
        assert alice.get(f"/jobs/{old_job.job_id}").status_code == 404
        assert alice.get(f"/jobs/{job_id}/download").status_code == 409
        assert alice.post("/jobs/demo", headers=WRITE).status_code == 429

        worker = JobWorker("public-test", PostgresJobQueue(postgres_connection_factory),
                           PostgresJobStore(postgres_connection_factory),
                           Path(__file__).resolve().parent.parent,
                           storage=LocalFileStorage(root))
        result = worker.run_once()
        assert result.job_id == job_id
        assert result.status.value == "completed"
        response = alice.get(f"/jobs/{job_id}/download")
        assert response.status_code == 200
        with ZipFile(BytesIO(response.content)) as archive:
            assert len(archive.namelist()) == 3
            assert all(name.endswith(".webp") for name in archive.namelist())
        assert bob.get(f"/jobs/{job_id}/download").status_code == 404


def test_upload_limits_and_cleanup(demo, postgres_connection_factory):
    app, store, root = demo
    client = new_client(app)
    for files in [
        [("files", ("invalid.png", b"bad", "image/png"))],
        [("files", ("huge.png", png((2001, 2001)), "image/png"))],
        [("files", ("big.png", b"x" * (MAX_FILE + 1), "image/png"))],
        [("files", (f"{n}.png", png(), "image/png")) for n in range(5)],
    ]:
        response = client.post("/jobs/images", files=files, headers=WRITE)
        assert response.status_code == 400, response.text
    assert client.get("/jobs").json() == []
    response = client.post("/jobs/images", files=[
        ("files", ("../../personal-name.png", png(), "image/png"))
    ], headers=WRITE)
    assert response.status_code == 202, response.text
    job_id = response.json()["job_id"]
    with postgres_connection_factory() as connection:
        prefix = connection.execute(
            "SELECT cleanup_input_dir FROM job_requests WHERE job_id = %s", (job_id,)
        ).fetchone()[0]
        connection.execute("UPDATE jobs SET created_at = now() - interval '2 hours' WHERE job_id = %s", (job_id,))
    assert (root / prefix / "0.png").exists()
    assert client.get("/jobs").json() == []
    assert client.get(f"/jobs/{job_id}").status_code == 404
    store.cleanup(LocalFileStorage(root), root)
    assert not (root / prefix).exists()
    with postgres_connection_factory() as connection:
        assert connection.execute("SELECT 1 FROM jobs WHERE job_id = %s", (job_id,)).fetchone() is None


def test_quota_is_atomic(demo):
    _, store, _ = demo
    def enqueue(_):
        try:
            store.enqueue("one-owner", ["image_data/uploads/test/0.png"], "image_data/uploads/test")
            return True
        except DemoBusy:
            return False
    with ThreadPoolExecutor(max_workers=5) as executor:
        assert sum(executor.map(enqueue, range(5))) == 1


def test_global_and_hourly_limits(demo, postgres_connection_factory):
    _, store, _ = demo
    for n in range(4):
        store.enqueue(str(n), ["unused"], "unused")
    with pytest.raises(DemoBusy):
        store.enqueue("fifth", ["unused"], "unused")
    with postgres_connection_factory() as connection:
        connection.execute("UPDATE jobs SET status='failed' WHERE demo_owner IS NOT NULL")
    for _ in range(7):
        store.enqueue("0", ["unused"], "unused")
        with postgres_connection_factory() as connection:
            connection.execute("UPDATE jobs SET status='failed' WHERE demo_owner='0'")
    with pytest.raises(DemoBusy):
        store.enqueue("0", ["unused"], "unused")
