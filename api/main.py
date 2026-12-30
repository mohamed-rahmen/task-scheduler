from fastapi import FastAPI
from resource_limits import detect_resource_limits
from fastapi import HTTPException
from api.job import Job
from api.job_store import JobStore
from pathlib import Path
from fastapi import BackgroundTasks
from uuid import uuid4
from fastapi import UploadFile, File
from api.upload_service import save_uploaded_images
from api.job_service import JobService
from image_task_factory import find_image_sources
from benchmark_storage import load_benchmark_results
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
import os
from api.repository_factory import create_job_repository
from api.job import JobStatus
from api.result_service import create_result_archive

app = FastAPI(
    title="TaskFlow API",
    version="0.1.0"
)
job_store = create_job_repository(
    os.getenv("TASKFLOW_JOB_STORE", "memory")
)
job_service = JobService(job_store)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "TaskFlow"
    }


@app.get("/system/resources")
def get_resources() -> dict[str, int]:
    limits = detect_resource_limits()

    return {
        "max_processes": limits.max_processes,
        "max_threads": limits.max_threads
    }


@app.get("/jobs/{job_id}")
def get_job(job_id: str) -> Job:
    job = job_store.get(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    return job


@app.get("/jobs")
def get_jobs() -> list[Job]:
    return job_store.list_jobs()


@app.post("/jobs/demo", status_code=202)
def create_demo_job(background_tasks: BackgroundTasks) -> Job:
    input_dir = PROJECT_ROOT / "image_data" / "input"

    if not input_dir.is_dir():
        raise HTTPException(
            status_code=400,
            detail="Input directory not found"
        )

    sources = find_image_sources(input_dir)

    if not sources:
        raise HTTPException(
            status_code=400,
            detail="No images found"
        )

    benchmark_path = PROJECT_ROOT / "image_benchmark_results.json"

    results = (
        load_benchmark_results(benchmark_path)
        if benchmark_path.exists()
        else []
    )

    job = job_store.create(len(sources))

    output_dir = PROJECT_ROOT / "image_data" / "output" / job.job_id

    background_tasks.add_task(
        job_service.execute,
        job.job_id,
        sources,
        output_dir,
        results
    )

    return job


@app.post("/jobs/images", status_code=202)
def create_image_job(
        background_tasks: BackgroundTasks,
        files: list[UploadFile] = File(...)
) -> Job:
    benchmark_path = PROJECT_ROOT / "image_benchmark_results.json"

    results = (
        load_benchmark_results(benchmark_path)
        if benchmark_path.exists()
        else []
    )

    input_dir = (
            PROJECT_ROOT / "image_data" / "uploads" / uuid4().hex
    )

    try:
        sources = save_uploaded_images(files, input_dir)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail="Invalid images or upload limits exceeded"
        ) from error

    job = job_store.create(len(sources))

    output_dir = PROJECT_ROOT / "image_data" / "output" / job.job_id

    background_tasks.add_task(
        job_service.execute_uploaded,
        job.job_id,
        sources,
        input_dir,
        output_dir,
        results
    )

    return job


@app.get("/jobs/{job_id}/download")
def download_job(job_id: str):
    job = job_store.get(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    if job.status != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=409,
            detail="Job is not completed"
        )

    output_dir = (
            PROJECT_ROOT / "image_data" / "output" / job.job_id
    )

    try:
        archive_path = create_result_archive(
            output_dir,
            job.completed_images
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Job results not found"
        )

    return FileResponse(
        archive_path,
        media_type="application/zip",
        filename="taskflow-" + job.job_id + ".zip",
        background=BackgroundTask(
            archive_path.unlink,
            missing_ok=True
        )
    )
