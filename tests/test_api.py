from fastapi.testclient import TestClient
from api.main import app
import api.main as api_main
from resource_limits import ResourceLimits
from api.job_store import JobStore
import pytest
from PIL import Image
from api.job_service import JobService
from io import BytesIO
from zipfile import ZipFile


def test_health() -> None:
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "ok",
        "service": "TaskFlow"
    }


def test_get_resources(monkeypatch) -> None:
    monkeypatch.setattr(
        api_main,
        "detect_resource_limits",
        lambda: ResourceLimits(3, 8)
    )

    client = TestClient(app)

    response = client.get("/system/resources")

    assert response.status_code == 200

    assert response.json() == {
        "max_processes": 3,
        "max_threads": 8
    }


def test_get_job(monkeypatch):
    client = TestClient(app)
    store = JobStore()
    job = store.create(32)

    monkeypatch.setattr(api_main, "job_store", store)

    response = client.get("/jobs/" + job.job_id)

    assert response.status_code == 200

    data = response.json()

    assert data["job_id"] == job.job_id
    assert data["total_images"] == 32
    assert data["status"] == "pending"


def test_get_job_not_found(monkeypatch):
    client = TestClient(app)
    store = JobStore()

    monkeypatch.setattr(api_main, "job_store", store)

    response = client.get("/jobs/unknown")

    assert response.status_code == 404
    assert response.json() == {"detail": "Job not found"}


def test_get_jobs(monkeypatch):
    client = TestClient(app)
    store = JobStore()

    first = store.create(10)
    second = store.create(20)

    monkeypatch.setattr(api_main, "job_store", store)

    response = client.get("/jobs")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2
    assert data[0]["job_id"] == first.job_id
    assert data[1]["job_id"] == second.job_id


def test_create_demo_job(tmp_path, monkeypatch):
    client = TestClient(app)
    store = JobStore()

    input_dir = tmp_path / "image_data" / "input"
    input_dir.mkdir(parents=True)

    Image.new("RGB", (100, 100), "red").save(
        input_dir / "test.png"
    )

    monkeypatch.setattr(api_main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(api_main, "job_store", store)
    monkeypatch.setattr(
        api_main,
        "job_service",
        JobService(store)
    )

    response = client.post("/jobs/demo")

    assert response.status_code == 202

    data = response.json()

    assert data["status"] == "pending"
    assert data["total_images"] == 1

    result = client.get("/jobs/" + data["job_id"]).json()

    assert result["status"] == "completed"
    assert result["completed_images"] == 1
    assert result["failed_images"] == 0


@pytest.mark.parametrize("directory_exists", [True, False])
def test_create_demo_job_without_images(
        tmp_path, monkeypatch, directory_exists
):
    client = TestClient(app)

    if directory_exists:
        input_dir = tmp_path / "image_data" / "input"
        input_dir.mkdir(parents=True)

    monkeypatch.setattr(api_main, "PROJECT_ROOT", tmp_path)

    response = client.post("/jobs/demo")

    assert response.status_code == 400


def test_create_image_job(tmp_path, monkeypatch):
    client = TestClient(app)
    store = JobStore()

    monkeypatch.setattr(api_main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(api_main, "job_store", store)
    monkeypatch.setattr(
        api_main, "job_service", JobService(store)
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

    result = client.get("/jobs/" + job_id).json()

    assert result["status"] == "completed"
    assert result["completed_images"] == 1

    output_dir = tmp_path / "image_data" / "output" / job_id
    assert len(list(output_dir.glob("*.webp"))) == 1

    uploads_dir = tmp_path / "image_data" / "uploads"
    assert list(uploads_dir.iterdir()) == []
    download = client.get("/jobs/" + job_id + "/download")

    assert download.status_code == 200
    assert download.headers["content-type"] == "application/zip"

    with ZipFile(BytesIO(download.content)) as archive:
        names = archive.namelist()

        assert len(names) == 1
        assert names[0].endswith(".webp")

        with Image.open(BytesIO(archive.read(names[0]))) as image:
            assert image.format == "WEBP"


def test_create_image_job_invalid_file(tmp_path, monkeypatch):
    client = TestClient(app)
    store = JobStore()

    monkeypatch.setattr(api_main, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(api_main, "job_store", store)

    response = client.post(
        "/jobs/images",
        files=[
            ("files", ("fake.png", b"invalid", "image/png"))
        ]
    )

    assert response.status_code == 400
    assert store.list_jobs() == []


def test_create_image_job_without_files():
    client = TestClient(app)

    response = client.post("/jobs/images")

    assert response.status_code == 422


def test_download_unknown_job(monkeypatch):
    client = TestClient(app)

    monkeypatch.setattr(api_main, "job_store", JobStore())

    response = client.get("/jobs/unknown/download")

    assert response.status_code == 404


@pytest.mark.parametrize("status", [
    "pending", "running", "failed"
])
def test_download_unfinished_job(monkeypatch, status):
    client = TestClient(app)
    store = JobStore()
    job = store.create(1)

    if status == "running":
        store.start(job.job_id)

    elif status == "failed":
        store.fail(job.job_id, "System error")

    monkeypatch.setattr(api_main, "job_store", store)

    response = client.get("/jobs/" + job.job_id + "/download")

    assert response.status_code == 409


def test_download_missing_results(tmp_path, monkeypatch):
    client = TestClient(app)
    store = JobStore()
    job = store.create(1)

    store.start(job.job_id)
    store.finish(job.job_id, 1, 0, 1.0)

    monkeypatch.setattr(api_main, "job_store", store)
    monkeypatch.setattr(api_main, "PROJECT_ROOT", tmp_path)

    response = client.get("/jobs/" + job.job_id + "/download")

    assert response.status_code == 404
