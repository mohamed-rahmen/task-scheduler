# TaskFlow

### Distributed Task Scheduling and Adaptive Execution Engine

[![CI](https://github.com/mohamed-rahmen/task-scheduler/actions/workflows/ci.yml/badge.svg)](https://github.com/mohamed-rahmen/task-scheduler/actions)
[![Release](https://img.shields.io/github/v/release/mohamed-rahmen/task-scheduler)](https://github.com/mohamed-rahmen/task-scheduler/releases/latest)

TaskFlow is a full-stack distributed task processing system that combines
adaptive execution, resource-aware scheduling, asynchronous job processing,
and horizontally scalable workers.

Image processing serves as a practical workload for demonstrating the
underlying scheduling and distributed execution architecture.

## Key Features

- Pluggable scheduling strategies: FIFO, Priority, and Shortest Job First.
- Thread-based concurrency and process-based parallelism.
- Benchmark-driven execution planning and runtime feedback.
- PostgreSQL-backed job queue with lease management, retries, and worker recovery.
- Horizontally scalable workers.
- Interchangeable local and AWS S3 storage backends.
- Interactive React dashboard with live job monitoring.
- Job Inspector and execution performance visualization.
- Responsive dark and light themes.
- Docker Compose orchestration.
- Automated CI/CD and versioned container image publishing.
- 339 automated backend and frontend tests.

## Architecture

```mermaid
flowchart TD
    Browser["React Dashboard"] <-->|HTTP| Nginx["Nginx"]
    Nginx <-->|REST API| API["FastAPI"]
    API --> DB[(PostgreSQL Job Queue)]
    API <--> Storage[(Shared Storage)]
    DB <--> W1["Worker 1 — Adaptive Execution Engine"]
    DB <--> W2["Worker 2 — Adaptive Execution Engine"]
    W1 <--> Storage
    W2 <--> Storage
```

The React dashboard communicates with the FastAPI backend through an Nginx
reverse proxy.

The API accepts asynchronous jobs and stores input files. Independent workers
claim jobs from PostgreSQL, process them using their own adaptive execution
engines, and publish the results to shared storage.

Workers can be scaled horizontally without changing the API or frontend.

## Technology Stack

| Component          | Technology                              |
|--------------------|-----------------------------------------|
| Backend            | Python 3.13, FastAPI, Uvicorn           |
| Frontend           | React, TypeScript, Vite                 |
| UI Icons           | Lucide React                            |
| Reverse Proxy      | Nginx                                   |
| Database           | PostgreSQL 16                           |
| Concurrency        | ThreadPoolExecutor, ProcessPoolExecutor |
| Image Processing   | Pillow                                  |
| Object Storage     | AWS S3, Boto3                           |
| Backend Testing    | Pytest, Moto, HTTPX2                    |
| Frontend Testing   | Vitest, React Testing Library, jsdom    |
| Static Analysis    | Oxlint                                  |
| Containerization   | Docker, Docker Compose                  |
| CI/CD              | GitHub Actions                          |
| Container Registry | GitHub Container Registry (GHCR)        |

## Quick Start

### Build from Source

Clone the repository:

```bash
git clone https://github.com/mohamed-rahmen/task-scheduler.git
cd task-scheduler
```

Create a `.env` file from `.env.example` and configure a unique local database
password using `TASKFLOW_DOCKER_DB_PASSWORD`.

Start the database, API, frontend, and two workers:

```bash
docker compose up --build -d --scale worker=2
```

### Access the Application

| Service                       | URL                          |
|-------------------------------|------------------------------|
| Dashboard                     | http://localhost:8080        |
| Interactive API Documentation | http://localhost:8000/docs   |
| API Health Check              | http://localhost:8000/health |

To stop the services while preserving stored data:

```bash
docker compose down
```

## Run the Published Release

TaskFlow publishes versioned backend and frontend container images
to GitHub Container Registry after successful CI validation.

### Published Container Images

| Component | Image                                                   |
|-----------|---------------------------------------------------------|
| Backend   | `ghcr.io/mohamed-rahmen/task-scheduler-backend:v1.0.0`  |
| Frontend  | `ghcr.io/mohamed-rahmen/task-scheduler-frontend:v1.0.0` |

Both images are publicly available.

To run the v1.0.0 release without building from source:

```bash
git clone --branch v1.0.0 https://github.com/mohamed-rahmen/task-scheduler.git
cd task-scheduler
```

Create a `.env` file from `.env.example` and configure a unique local
database password.

### Linux / macOS

```bash
export TASKFLOW_BACKEND_IMAGE=ghcr.io/mohamed-rahmen/task-scheduler-backend:v1.0.0
export TASKFLOW_FRONTEND_IMAGE=ghcr.io/mohamed-rahmen/task-scheduler-frontend:v1.0.0
```

### Windows PowerShell

```powershell
$env:TASKFLOW_BACKEND_IMAGE = "ghcr.io/mohamed-rahmen/task-scheduler-backend:v1.0.0"
$env:TASKFLOW_FRONTEND_IMAGE = "ghcr.io/mohamed-rahmen/task-scheduler-frontend:v1.0.0"
```

Start the published release:

```bash
docker compose up -d --no-build --pull always --scale worker=2
```

Open the dashboard:

[http://localhost:8080](http://localhost:8080)

The published v1.0.0 images have been pulled and started in an isolated
Docker Compose environment, and successfully validated using end-to-end
smoke tests.

[View the official v1.0.0 release](https://github.com/mohamed-rahmen/task-scheduler/releases/tag/v1.0.0)

## Dashboard

![TaskFlow Dashboard](docs/images/dashboard.png)

The frontend provides:

- Live system monitoring and job statistics.
- Multi-image drag-and-drop submissions.
- Job status updates and image processing progress.
- Job search, status filtering, and newest-first ordering.
- Interactive Job Inspector with execution stages, processing progress,
  error details, and downloadable results.
- Execution duration charts for recent completed jobs.
- Image processing statistics and job completion rates.
- Responsive light and dark themes with persistent theme preferences.
- Downloadable processed results as ZIP archives.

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

TaskFlow includes automated tests covering backend execution, scheduling,
persistence, storage, API behavior, frontend components, and system integration.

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

PostgreSQL integration tests require a dedicated test database and
`TASKFLOW_RUN_DB_TESTS=1`.

### Frontend Tests

```bash
cd frontend
npm ci
npm test
npm run lint
npm run build
```

### Docker End-to-End Smoke Test

With Docker Compose running, execute from the repository root:

```bash
python docker_smoke_test.py
```

The smoke test submits four concurrent image processing jobs and verifies
successful execution, job completion, ZIP downloads, and valid WEBP output.

To test the complete stack through the Nginx frontend proxy:

Linux / macOS:

```bash
TASKFLOW_SMOKE_BASE_URL=http://127.0.0.1:8080/api python docker_smoke_test.py
```

Windows PowerShell:

```powershell
$env:TASKFLOW_SMOKE_BASE_URL = "http://127.0.0.1:8080/api"
python docker_smoke_test.py
Remove-Item Env:TASKFLOW_SMOKE_BASE_URL
```

## Continuous Integration and Delivery

TaskFlow uses GitHub Actions to automate testing, validation, and release
publishing.

### Continuous Integration

The CI workflow runs on pushes and pull requests targeting the main branch:

1. Backend unit and PostgreSQL integration tests.
2. Frontend component and application tests.
3. Frontend lint and production build.
4. Full-stack Docker Compose startup.
5. API and frontend proxy health checks.
6. End-to-end smoke tests.

### Continuous Delivery

The release workflow runs when a version tag, such as `v1.0.0`, is pushed.

```mermaid
flowchart LR
    Tag["Version Tag"] --> CI["Automated CI"]
    CI --> Build["Build Docker Images"]
    Build --> Publish["Publish to GHCR"]
```

The release pipeline:

- Reuses the complete CI workflow.
- Prevents publishing when validation fails.
- Builds separate backend and frontend container images.
- Publishes versioned images to GitHub Container Registry.
- Associates container images with their source repository and Git revision.

## Engineering Highlights

- Atomic job claiming and lease-based worker recovery.
- Adaptive execution planning with resource limits.
- Benchmark-driven scheduling and runtime feedback.
- Storage abstraction through dependency injection.
- Cross-platform multiprocessing using an explicit spawn context.
- Horizontal worker scalability.
- Persistent Docker volumes.
- Non-root API, worker, and frontend containers.
- Reusable CI workflows and automated versioned releases.
- Separation of frontend, API, execution engine, persistence, and storage.

## Deployment Scope

The system has been validated locally with Docker Compose, through GitHub
Actions on Linux, and by independently running the published v1.0.0
container images.

AWS S3 integration has been tested using Moto. Deployment against live AWS
infrastructure has not yet been verified.

The application is intended for local execution and engineering
demonstration. The default Docker Compose configuration binds the API
and frontend to localhost.

Authentication and multi-tenant isolation are not implemented.
The application should not be directly exposed to the public internet
without additional security controls.

## Author

**Mohammad Abd El Rahman**

B.Sc. in Computer Science and Mathematics — The Hebrew University of Jerusalem

[GitHub](https://github.com/mohamed-rahmen) |
[LinkedIn](https://www.linkedin.com/in/mohamed-abd-alrahmen/)