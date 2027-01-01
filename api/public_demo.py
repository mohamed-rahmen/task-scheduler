"""Opt-in, anonymous public API. Run only with an isolated database and volume."""
import asyncio
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from PIL import Image, ImageDraw
from starlette.background import BackgroundTask
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from api.demo_session import COOKIE, SESSION_SECONDS, DemoSession
from api.demo_store import DemoBusy, DemoStore, HEX_ID
from api.job import JobStatus
from api.local_storage import LocalFileStorage
from api.postgres_job_queue import PostgresJobQueue
from api.result_service import create_storage_result_archive
from api.storage_service import publish_job_inputs
from api.upload_service import save_uploaded_images
from resource_limits import detect_resource_limits

logger = logging.getLogger(__name__)
MIB = 1024 * 1024
MAX_FILES = 4
MAX_FILE = 3 * MIB
MAX_TOTAL = 10 * MIB
MAX_PIXELS = 4_000_000
MAX_BODY = 12 * MIB


def create_app(*, secret=None, store=None, storage_root=None, recover=None):
    session = DemoSession(secret if secret is not None else os.environ["TASKFLOW_DEMO_SECRET"])
    if store is None:
        # A demo must use its own, explicitly selected queue and storage.
        expected = {
            "TASKFLOW_JOB_STORE": "postgres",
            "TASKFLOW_EXECUTION_MODE": "queue",
            "TASKFLOW_FILE_STORAGE": "local",
            "TASKFLOW_DEMO_ISOLATED": "1",
        }
        if any(os.getenv(key) != value for key, value in expected.items()):
            raise RuntimeError("Public demo requires isolated PostgreSQL queue and local storage")
        store = DemoStore()
        recover = PostgresJobQueue().recover_expired_jobs
    root = Path(storage_root if storage_root is not None else os.environ["TASKFLOW_STORAGE_ROOT"]).resolve()
    storage = LocalFileStorage(root)
    # One validation / sample upload at a time limits peak RAM on the micro VM.
    admission = asyncio.Semaphore(1)

    async def cleanup_loop():
        while True:
            try:
                if recover is not None:
                    await run_in_threadpool(recover)
                await run_in_threadpool(store.cleanup, storage, root)
            except Exception:
                logger.exception("Demo cleanup failed; will retry")
            await asyncio.sleep(60)

    @asynccontextmanager
    async def lifespan(_app):
        task = asyncio.create_task(cleanup_loop())
        try:
            yield
        finally:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    app = FastAPI(title="TaskFlow Public Demo", docs_url=None, redoc_url=None,
                  openapi_url=None, lifespan=lifespan)

    @app.middleware("http")
    async def no_cache(request: Request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.exception_handler(DemoBusy)
    async def busy(_request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=429,
                            headers={"Retry-After": "30"})

    def require_owner(request: Request, *, write=False):
        if write and request.headers.get("X-TaskFlow-Demo") != "1":
            raise HTTPException(403, "Open the demo in your browser and try again.")
        owner = session.owner(request.cookies.get(COOKIE))
        if owner is None:
            raise HTTPException(403 if write else 404, "Session not found. Reload the demo." if write else "Job not found")
        return owner

    def publish(owner, sources):
        keys, prefix = publish_job_inputs(storage, sources)
        try:
            return store.enqueue(owner, keys, prefix)
        except DemoBusy:
            storage.delete_prefix(prefix)
            raise
        # On unknown DB/commit failures, leave inputs for the orphan sweeper:
        # deleting now might break a job whose commit actually succeeded.

    def save_and_publish(owner, files):
        with TemporaryDirectory(prefix="taskflow-demo-") as tmp:
            paths = save_uploaded_images(
                files, Path(tmp) / "images", max_files=MAX_FILES,
                max_file_size=MAX_FILE, max_total_size=MAX_TOTAL,
                max_pixels=MAX_PIXELS
            )
            return publish(owner, paths)

    def sample_and_publish(owner):
        with TemporaryDirectory(prefix="taskflow-samples-") as tmp:
            paths = []
            for index, color in enumerate(("#174566", "#145e4c", "#694d87")):
                image = Image.new("RGB", (640, 480), color)
                draw = ImageDraw.Draw(image)
                draw.ellipse((120, 60, 520, 420), fill="#55b8df")
                draw.rectangle((250, 170, 390, 310), fill="#f2e9cb")
                path = Path(tmp) / f"sample-{index + 1}.png"
                image.save(path)
                image.close()
                paths.append(path)
            return publish(owner, paths)

    @app.get("/health")
    def health():
        return {"status": "ok", "service": "TaskFlow", "demo_mode": True}

    @app.get("/system/resources")
    def resources():
        limits = detect_resource_limits()
        return {"max_processes": limits.max_processes, "max_threads": limits.max_threads}

    @app.get("/jobs")
    def jobs(request: Request, response: Response):
        token = request.cookies.get(COOKIE)
        owner = session.owner(token)
        if owner is None:
            token = session.create()
            owner = session.owner(token)
            response.set_cookie(COOKIE, token, max_age=SESSION_SECONDS,
                                secure=True, httponly=True, samesite="strict", path="/")
        return store.list_jobs(owner)

    def owned_job(request, job_id):
        owner = require_owner(request)
        record = store.get(owner, job_id) if HEX_ID.fullmatch(job_id) else None
        if record is None:
            raise HTTPException(404, "Job not found")
        return record

    @app.get("/jobs/{job_id}")
    def job(request: Request, job_id: str):
        return owned_job(request, job_id)[0]

    @app.get("/jobs/{job_id}/download")
    def download(request: Request, job_id: str):
        job, token = owned_job(request, job_id)
        if job.status != JobStatus.COMPLETED:
            raise HTTPException(409, "Job is not completed")
        if not token or not HEX_ID.fullmatch(token):
            raise HTTPException(404, "Job results not found")
        try:
            path = create_storage_result_archive(storage,
                f"image_data/output/{job_id}/{token}", job.completed_images)
        except (OSError, ValueError):
            raise HTTPException(404, "Job results not found") from None
        return FileResponse(path, media_type="application/zip",
                            filename=f"taskflow-{job_id}.zip",
                            background=BackgroundTask(path.unlink, missing_ok=True))

    @app.post("/jobs/images", status_code=202)
    async def images(request: Request):
        owner = require_owner(request, write=True)
        try:
            length = int(request.headers.get("content-length", ""))
        except ValueError:
            raise HTTPException(411, "Content length required") from None
        if not 0 < length <= MAX_BODY:
            raise HTTPException(413, "Upload exceeds demo limits")
        if not request.headers.get("content-type", "").lower().startswith("multipart/form-data;"):
            raise HTTPException(415, "Multipart image upload required")
        if admission.locked():
            raise DemoBusy("Another upload is being validated. Try again shortly.")
        async with admission:
            await run_in_threadpool(store.check_quota, owner)
            async with request.form(max_files=MAX_FILES, max_fields=0) as form:
                entries = list(form.multi_items())
                if not entries or any(k != "files" or not isinstance(v, UploadFile) for k, v in entries):
                    raise HTTPException(400, "Upload PNG or JPEG images in the files field.")
                try:
                    return await run_in_threadpool(save_and_publish, owner, [v for _, v in entries])
                except ValueError as exc:
                    raise HTTPException(400, str(exc)) from None

    @app.post("/jobs/demo", status_code=202)
    async def demo(request: Request):
        owner = require_owner(request, write=True)
        if admission.locked():
            raise DemoBusy("Another upload is being validated. Try again shortly.")
        async with admission:
            await run_in_threadpool(store.check_quota, owner)
            return await run_in_threadpool(sample_and_publish, owner)

    return app
