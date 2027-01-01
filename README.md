# TaskFlow

### Distributed Task Scheduling and Adaptive Execution Engine

[![CI](https://github.com/mohamed-rahmen/task-scheduler/actions/workflows/ci.yml/badge.svg)](https://github.com/mohamed-rahmen/task-scheduler/actions)

TaskFlow is a full-stack distributed task processing system that combines adaptive execution, resource-aware scheduling,
asynchronous job processing, and horizontally scalable workers.

Image processing serves as a practical workload for demonstrating the underlying scheduling, concurrency, and
distributed execution architecture.

## Key Features

- Pluggable scheduling strategies: FIFO, Priority, and Shortest Job First.
- Thread-based concurrency and process-based parallelism.
- Benchmark-driven execution planning and runtime feedback.
- PostgreSQL-backed job queue with lease management, retries, and worker recovery.
- Horizontally scalable workers and interchangeable local and AWS S3 storage backends.
- Interactive React dashboard with automatic job polling.
- Drag-and-drop uploads, job inspection, filtering, and downloadable results.
- Execution performance visualization and persistent light/dark themes.
- Full-stack Docker Compose orchestration and automated CI.

## Architecture

```mermaid
flowchart TD
    Client["Browser — React Dashboard"] <--> Nginx["Nginx — Frontend and Reverse Proxy"]
    Nginx <--> API["FastAPI REST API"]
    API <--> DB[(PostgreSQL Job Queue)]
    API <--> Storage[(Shared Storage)]
    DB <--> W1["Worker 1 — Adaptive Execution Engine"]
    DB <--> W2["Worker 2 — Adaptive Execution Engine"]
    W1 <--> Storage
    W2 <--> Storage
```

Nginx serves the production React application and forwards API requests to FastAPI. The API accepts asynchronous jobs
and stores input files.

Independent workers claim jobs from PostgreSQL, process them using their own adaptive execution engines, and publish the
results to shared storage.

## Technology Stack

| Component        | Technology                              |
|------------------|-----------------------------------------|
| Backend          | Python 3.13, FastAPI, Uvicorn           |
| Frontend         | React, TypeScript, Vite                 |
| Database         | PostgreSQL                              |
| Concurrency      | ThreadPoolExecutor, ProcessPoolExecutor |
| Image Processing | Pillow                                  |
| Object Storage   | AWS S3, Boto3                           |
| Reverse Proxy    | Nginx                                   |
| Backend Testing  | Pytest, Moto, HTTPX2                    |
| Frontend Testing | Vitest, React Testing Library           |
| Containerization | Docker, Docker Compose                  |
| CI               | GitHub Actions                          |

## Quick Start

Clone the repository:

```bash
git clone https://github.com/mohamed-rahmen/task-scheduler.git
cd task-scheduler
```

Create a `.env` file from `.env.example` and configure a unique local database password.

With Docker and Docker Compose available, start the complete application:

```bash
docker compose up --build -d --scale worker=2
```

| Service                | URL                          |
|------------------------|------------------------------|
| TaskFlow Dashboard     | http://localhost:8080        |
| REST API Documentation | http://localhost:8000/docs   |
| API Health             | http://localhost:8000/health |

To stop the application while preserving persistent volumes:

```bash
docker compose down
```

## Dashboard

![TaskFlow Dashboard](docs/images/dashboard.png)
The frontend provides:

- Live system monitoring and job statistics.
- Multi-image drag-and-drop submissions.
- Job status updates and image processing progress.
- Job search, status filtering, and newest-first ordering.
- Interactive Job Inspector with execution stages, processing progress, error details, and downloadable results.
- Execution duration charts for recent completed jobs.
- Responsive light and dark themes.

## API Endpoints

| Method | Endpoint                  | Description                    |
|--------|---------------------------|--------------------------------|
| GET    | `/health`                 | Service health                 |
| GET    | `/system/resources`       | Available execution resources  |
| POST   | `/jobs/images`            | Submit an image processing job |
| GET    | `/jobs`                   | List jobs                      |
| GET    | `/jobs/{job_id}`          | Retrieve job status            |
| GET    | `/jobs/{job_id}/download` | Download processed results     |

## Testing

TaskFlow includes **339 automated tests**.

| Test Suite | Tests |
|------------|------:|
| Backend    |   303 |
| Frontend   |    36 |
| Total      |   339 |

### Backend Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

PostgreSQL integration tests require a dedicated test database, appropriate database environment variables, and
`TASKFLOW_RUN_DB_TESTS=1`.

### Frontend Checks

```bash
npm --prefix frontend ci
npm --prefix frontend test
npm --prefix frontend run lint
npm --prefix frontend run build
```

### Docker Smoke Tests

With Docker Compose running:

```bash
python docker_smoke_test.py
```

To verify the complete API path through Nginx:

```bash
TASKFLOW_SMOKE_BASE_URL=http://127.0.0.1:8080/api python docker_smoke_test.py
```

On Windows PowerShell:

```powershell
$env:TASKFLOW_SMOKE_BASE_URL = "http://127.0.0.1:8080/api"
python docker_smoke_test.py
Remove-Item Env:TASKFLOW_SMOKE_BASE_URL
```

## Continuous Integration

GitHub Actions automatically executes:

1. Backend unit and PostgreSQL integration tests.
2. Frontend component and integration tests.
3. Frontend linting and production build.
4. Full-stack Docker Compose build.
5. Frontend static asset verification.
6. Direct API and Nginx-proxied smoke tests.

## Engineering Highlights

- Atomic job claiming and lease-based worker recovery.
- Adaptive execution planning with resource limits.
- Storage abstraction through dependency injection.
- Cross-platform multiprocessing using an explicit spawn context.
- Reusable React components and typed API communication.
- Automatic polling with lifecycle cleanup.
- Multi-stage Docker builds and persistent volumes.
- Non-root backend and frontend application containers.

## Deployment Scope

TaskFlow has been validated locally with Docker Compose and through GitHub Actions on Linux.

AWS S3 integration has been tested using Moto; deployment against live AWS infrastructure has not yet been verified.

The current application is intended for local demonstration. Authentication, per-user job isolation, and public internet
deployment are outside the current deployment scope.

## Author

**Mohammad Abd El Rahman**

B.Sc. in Computer Science and Mathematics — The Hebrew University of Jerusalem

[LinkedIn](https://www.linkedin.com/in/mohamed-abd-alrahmen/)