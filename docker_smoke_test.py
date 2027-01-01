import os
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from time import monotonic, sleep
from zipfile import ZipFile

import httpx2 as httpx
from PIL import Image

BASE_URL = os.getenv(
    "TASKFLOW_SMOKE_BASE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


def submit_job(data):
    response = httpx.post(
        BASE_URL + "/jobs/images",
        files={"files": ("test.png", data, "image/png")},
        timeout=30
    )

    response.raise_for_status()
    return response.json()["job_id"]


def verify_job(job_id):
    deadline = monotonic() + 60

    while monotonic() < deadline:
        response = httpx.get(
            BASE_URL + "/jobs/" + job_id
        )

        response.raise_for_status()

        job = response.json()

        if job["status"] == "failed":
            raise RuntimeError(f"Job failed: {job_id}")

        if job["status"] == "completed":
            assert job["completed_images"] == 1
            assert job["failed_images"] == 0
            break

        sleep(0.5)

    else:
        raise TimeoutError(f"Job timed out: {job_id}")

    response = httpx.get(
        BASE_URL + "/jobs/" + job_id + "/download"
    )

    response.raise_for_status()

    with ZipFile(BytesIO(response.content)) as archive:
        names = archive.namelist()

        assert len(names) == 1

        with Image.open(
                BytesIO(archive.read(names[0]))
        ) as image:
            assert image.format == "WEBP"
            image.load()

    print(f"Job {job_id}: PASS")


if __name__ == "__main__":
    print(f"Smoke test target: {BASE_URL}")

    buffer = BytesIO()

    Image.new("RGB", (1200, 800), "blue").save(
        buffer,
        format="PNG"
    )

    data = buffer.getvalue()

    with ThreadPoolExecutor(max_workers=4) as pool:
        job_ids = list(pool.map(submit_job, [data] * 4))

    for job_id in job_ids:
        verify_job(job_id)

    print("Docker smoke test passed")
