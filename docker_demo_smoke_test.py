"""Integration smoke test of the public Docker overlay on a private CI runner.

The CI proxy is plain HTTP, not the public deployment's HTTPS. Explicitly
forwarding the Secure cookie simulates the browser's HTTPS cookie handling;
the deployed browser must use HTTPS.
"""
from contextlib import closing
from io import BytesIO
from time import monotonic, sleep
from zipfile import ZipFile

import httpx2
from PIL import Image

BASE = "http://127.0.0.1:8080/api"
WRITE = {"X-TaskFlow-Demo": "1"}


def browser():
    client = httpx2.Client(base_url=BASE, timeout=20)
    response = client.get("/jobs")
    response.raise_for_status()
    assert response.json() == []
    cookie = client.cookies.get("__Host-taskflow-demo")
    assert cookie
    assert "secure" in response.headers["set-cookie"].lower()
    client.headers["Cookie"] = "__Host-taskflow-demo=" + cookie
    return client


def complete(client, job):
    job_id = job["job_id"]
    deadline = monotonic() + 90
    while monotonic() < deadline:
        response = client.get(f"/jobs/{job_id}")
        response.raise_for_status()
        result = response.json()
        if result["status"] == "completed":
            return
        assert result["status"] != "failed", result
        sleep(2)
    raise AssertionError("Demo job timed out")


def main():
    with closing(browser()) as alice, closing(browser()) as bob:
        assert alice.get("/health").json()["demo_mode"] is True
        assert alice.post("/jobs/demo").status_code == 403
        response = alice.post("/jobs/demo", headers=WRITE)
        response.raise_for_status()
        job = response.json()
        complete(alice, job)
        assert bob.get("/jobs").json() == []
        assert bob.get(f"/jobs/{job['job_id']}").status_code == 404
        assert bob.get(f"/jobs/{job['job_id']}/download").status_code == 404
        response = alice.get(f"/jobs/{job['job_id']}/download")
        response.raise_for_status()
        with ZipFile(BytesIO(response.content)) as archive:
            assert len(archive.namelist()) == 3

        image = BytesIO()
        Image.new("RGB", (120, 80), "blue").save(image, format="PNG")
        response = bob.post("/jobs/images", headers=WRITE,
                            files={"files": ("upload.png", image.getvalue(), "image/png")})
        response.raise_for_status()
        job = response.json()
        complete(bob, job)
        assert alice.get(f"/jobs/{job['job_id']}/download").status_code == 404
        response = bob.get(f"/jobs/{job['job_id']}/download")
        response.raise_for_status()
        with ZipFile(BytesIO(response.content)) as archive:
            assert len(archive.namelist()) == 1
        print("Public demo Docker smoke test passed")


if __name__ == "__main__":
    main()
