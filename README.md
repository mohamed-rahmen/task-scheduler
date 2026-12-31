# TaskFlow

### Distributed Task Scheduling and Adaptive Execution Engine

[![CI](https://github.com/mohamed-rahmen/task-scheduler/actions/workflows/ci.yml/badge.svg)](https://github.com/mohamed-rahmen/task-scheduler/actions)

TaskFlow is a Python-based distributed task processing system that combines adaptive execution, resource-aware scheduling, asynchronous job processing, and scalable workers.

Image processing serves as a practical workload for demonstrating the underlying scheduling and distributed execution architecture.

## Key Features

- Pluggable scheduling strategies: FIFO, Priority, and Shortest Job First.
- Thread-based concurrency and process-based parallelism.
- Benchmark-driven execution planning and runtime feedback.
- PostgreSQL-backed job queue with lease management, retries, and worker recovery.
- Horizontally scalable workers and interchangeable local and AWS S3 storage backends.
- Docker Compose orchestration and automated CI with 303 tests.

## Architecture

```mermaid
flowchart TD
    Client[Client] --> API[FastAPI REST API]
    API --> DB[(PostgreSQL Job Queue)]
    API <--> Storage[(Shared Storage)]
    DB <--> W1["Worker 1 — Adaptive Execution Engine"]
    DB <--> W2["Worker 2 — Adaptive Execution Engine"]
    W1 <--> Storage
    W2 <--> Storage
```

The API accepts asynchronous jobs and stores input files. Independent workers claim jobs from PostgreSQL, process them using their own adaptive execution engines, and publish the results to shared storage.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.13 |
| API | FastAPI, Uvicorn |
| Database | PostgreSQL |
| Concurrency | ThreadPoolExecutor, ProcessPoolExecutor |
| Image Processing | Pillow |
| Object Storage | AWS S3, Boto3 |
| Testing | Pytest, Moto, HTTPX2 |
| Containerization | Docker, Docker Compose |
| CI | GitHub Actions |

## Quick Start

Clone the repository:

```bash
git clone https://github.com/mohamed-rahmen/task-scheduler.git
cd task-scheduler
```

Create a `.env` file from `.env.example` and configure a unique local database password.

Start the API, database, and workers:

```bash
docker compose up --build -d --scale worker=2
```

Open the interactive API documentation:

http://localhost:8000/docs

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Service health |
| GET | `/system/resources` | Available execution resources |
| POST | `/jobs/images` | Submit an image processing job |
| GET | `/jobs` | List jobs |
| GET | `/jobs/{job_id}` | Retrieve job status |
| GET | `/jobs/{job_id}/download` | Download processed results |

## Testing

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

PostgreSQL integration tests require a dedicated test database and `TASKFLOW_RUN_DB_TESTS=1`.

With Docker Compose running, execute:

```bash
python docker_smoke_test.py
```

GitHub Actions automatically runs the complete test suite and Docker end-to-end smoke tests on pushes and pull requests targeting the main branch.

## Engineering Highlights

- Atomic job claiming and lease-based worker recovery.
- Adaptive execution planning with resource limits.
- Storage abstraction through dependency injection.
- Cross-platform multiprocessing using an explicit spawn context.
- Persistent Docker volumes and non-root application containers.

## Deployment Scope

The system has been validated locally with Docker Compose and through GitHub Actions on Linux. AWS S3 integration has been tested using Moto; deployment against live AWS infrastructure has not yet been verified.

## Author

Mohammad Abd El Rahman

B.Sc. in Computer Science and Mathematics — The Hebrew University of Jerusalem
