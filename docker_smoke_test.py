from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

import httpx
from PIL import Image


def submit_job(data):
    response = httpx.post(
        "http://localhost:8000/jobs/images",
        files={"files": ("test.png", data, "image/png")},
        timeout=30
    )

    response.raise_for_status()
    return response.json()["job_id"]


if __name__ == "__main__":
    buffer = BytesIO()
    Image.new("RGB", (1200, 800), "blue").save(
        buffer, format="PNG"
    )

    data = buffer.getvalue()

    with ThreadPoolExecutor(max_workers=4) as pool:
        for job_id in pool.map(submit_job, [data] * 4):
            print(job_id)