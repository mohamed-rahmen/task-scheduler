# TaskFlow

### Distributed Task Scheduling and Adaptive Execution Engine

[![CI](https://github.com/mohamed-rahmen/task-scheduler/actions/workflows/ci.yml/badge.svg)](https://github.com/mohamed-rahmen/task-scheduler/actions)
[![Release](https://img.shields.io/github/v/release/mohamed-rahmen/task-scheduler)](https://github.com/mohamed-rahmen/task-scheduler/releases/latest)
![Tests](https://img.shields.io/badge/tests-348-blue)
![Deployment](https://img.shields.io/badge/deployment-Oracle%20Cloud-red)

**[Live Demo](https://158-178-129-8.sslip.io/)** |
**[Latest Release](https://github.com/mohamed-rahmen/task-scheduler/releases/latest)**

TaskFlow is a full-stack distributed task processing system that combines
adaptive execution, resource-aware scheduling, asynchronous job processing,
and horizontally scalable workers.

Image processing serves as a practical workload for demonstrating the
underlying scheduling and distributed execution architecture.

## Live Demo

**[Launch TaskFlow](https://158-178-129-8.sslip.io/)**

The public demo runs on Oracle Cloud Infrastructure (OCI) over HTTPS.

No installation or registration is required.

- Run a built-in sample job or upload your own images.
- Monitor asynchronous execution and processing progress.
- Inspect job details and execution performance.
- Download processed images as ZIP archives.

The demo uses isolated browser sessions, restricted uploads, and rate limiting.
Please use non-sensitive images.

![TaskFlow Dashboard](docs/images/dashboard.png)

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
- Session-isolated public demo with protected result downloads.
- Docker Compose orchestration.
- Automated CI/CD and versioned container image publishing.
- 348 automated backend and frontend tests.
- Live cloud deployment with HTTPS.

## Architecture

```mermaid
flowchart TD
    Browser["React Dashboard"] <-->|HTTPS| Caddy["Caddy - TLS"]
    Caddy <-->|HTTP| Nginx["Nginx"]
    Nginx <-->|REST API| API["FastAPI"]
    API --> DB[(PostgreSQL Job Queue)]
    API <--> Storage[(Shared Storage)]
    DB <--> W1["Worker 1 - Adaptive Execution Engine"]
    DB <--> W2["Worker 2 - Adaptive Execution Engine"]
    W1 <--> Storage
    W2 <--> Storage
```

The diagram illustrates the cloud deployment architecture with horizontally
scalable workers.

The React dashboard communicates with the FastAPI backend through an Nginx
reverse proxy. In the public deployment, Caddy provides HTTPS termination.

The API accepts asynchronous jobs and stores input files. Independent workers
claim jobs from PostgreSQL, process them using their own adaptive execution
engines, and publish the results to shared storage.

Workers can be scaled horizontally without changing the API or frontend.

## Technology Stack

| Component            | Technology                              |
|----------------------|-----------------------------------------|
| Backend              | Python 3.13, FastAPI, Uvicorn           |
| Frontend             | React, TypeScript, Vite                 |
| UI Icons             | Lucide React                            |
| Reverse Proxy        | Nginx, Caddy                            |
| Database             | PostgreSQL 16                           |
| Concurrency          | ThreadPoolExecutor, ProcessPoolExecutor |
| Image Processing     | Pillow                                  |
| Object Storage       | AWS S3, Boto3                           |
| Backend Testing      | Pytest, Moto, HTTPX2                    |
| Frontend Testing     | Vitest, React Testing Library, jsdom    |
| Static Analysis      | Oxlint                                  |
| Containerization     | Docker, Docker Compose                  |
| CI/CD                | GitHub Actions                          |
| Container Registry   | GitHub Container Registry (GHCR)        |
| Cloud Infrastructure | Oracle Cloud Infrastructure             |
| Operating System     | Ubuntu 24.04 LTS                        |
| TLS                  | Let's Encrypt                           |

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
| Backend   | `ghcr.io/mohamed-rahmen/task-scheduler-backend:v1.1.0`  |
| Frontend  | `ghcr.io/mohamed-rahmen/task-scheduler-frontend:v1.1.0` |

Both images are publicly available.

To run the v1.1.0 release without building from source:

```bash
git clone --branch v1.1.0 https://github.com/mohamed-rahmen/task-scheduler.git
cd task-scheduler
```

Create a `.env` file from `.env.example` and configure a unique local
database password.

### Linux / macOS

```bash
export TASKFLOW_BACKEND_IMAGE=ghcr.io/mohamed-rahmen/task-scheduler-backend:v1.1.0
export TASKFLOW_FRONTEND_IMAGE=ghcr.io/mohamed-rahmen/task-scheduler-frontend:v1.1.0
```

### Windows PowerShell

```powershell
$env:TASKFLOW_BACKEND_IMAGE = "ghcr.io/mohamed-rahmen/task-scheduler-backend:v1.1.0"
$env:TASKFLOW_FRONTEND_IMAGE = "ghcr.io/mohamed-rahmen/task-scheduler-frontend:v1.1.0"
```

Start the published release:

```bash
docker compose up -d --no-build --pull always --scale worker=2
```

Open the dashboard:

[http://localhost:8080](http://localhost:8080)

The published v1.1.0 images have been validated through automated CI
and deployed to Oracle Cloud Infrastructure.

[View the official v1.1.0 release](https://github.com/mohamed-rahmen/task-scheduler/releases/tag/v1.1.0)

## Dashboard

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

When accessed through the frontend reverse proxy, API requests use the
`/api` prefix.

## Testing

TaskFlow includes automated tests covering backend execution, scheduling,
persistence, storage, API behavior, frontend components, and system integration.

| Test Suite | Tests |
|------------|------:|
| Backend    |   308 |
| Frontend   |    40 |
| Total      |   348 |

Additional Docker end-to-end smoke tests validate the integrated system.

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

### Public Demo Smoke Test

The CI pipeline also runs `docker_demo_smoke_test.py` against the
public-demo configuration to validate demo behavior and session isolation.

The live cloud deployment has additionally been manually validated for:

- HTTPS connectivity.
- Built-in sample job execution.
- Real image uploads and processing.
- ZIP result downloads.
- Independent browser sessions.
- Cross-session job access protection.
- Cross-session result download protection.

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
7. Public demo smoke tests.

### Continuous Delivery

The release workflow runs when a version tag, such as `v1.1.0`, is pushed.

```mermaid
flowchart LR
    Tag["Version Tag"] --> CI["Automated CI"]
    CI --> Build["Build Docker Images"]
    Build --> Publish["Publish to GHCR"]
    Publish --> Deploy["Manual Cloud Deployment"]
```

The release pipeline:

- Reuses the complete CI workflow.
- Prevents publishing when validation fails.
- Builds separate backend and frontend container images.
- Publishes versioned images to GitHub Container Registry.
- Associates container images with their source repository and Git revision.

Cloud deployment is performed separately using the published container images.

## Cloud Deployment

The public demo runs on Oracle Cloud Infrastructure using Ubuntu 24.04,
Docker Compose, and versioned v1.1.0 container images.

```mermaid
flowchart TD
    Internet["Public Internet"]
    Internet -->|HTTPS 443| Caddy["Caddy Reverse Proxy"]

    subgraph OCI["Oracle Cloud VM"]
        Caddy --> Nginx["Frontend / Nginx"]
        Nginx --> API["FastAPI"]
        API --> DB[(PostgreSQL)]
        DB <--> Worker["TaskFlow Worker"]
        API <--> Storage[(Shared Storage)]
        Worker <--> Storage
    end
```

### Deployment Configuration

- Caddy reverse proxy with automatic TLS certificates.
- HTTPS encryption using Let's Encrypt.
- HTTP Strict Transport Security (HSTS).
- OCI network security rules and host-level firewall.
- Loopback-only API and frontend port bindings.
- Internal PostgreSQL and worker services.
- Persistent database volumes.
- Versioned container images from GHCR.

The current public demo uses one worker. The architecture supports
horizontal worker scaling.

## Public Demo Security

The public-demo configuration adds security controls intended for
anonymous engineering demonstrations:

- Cookie-based session isolation.
- Session-scoped job visibility.
- Protected job details and result downloads.
- Secure, HttpOnly session cookies.
- Request rate limiting.
- Upload restrictions.
- Security-related HTTP response headers.
- HTTPS-only public access to application data.

The public demo does not implement a complete user authentication,
account management, or production-grade multi-tenant authorization system.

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
- Session-scoped public demo access.
- Cloud deployment with TLS termination and network isolation.
- Separation of frontend, API, execution engine, persistence, and storage.

## Deployment Scope

TaskFlow has been validated locally with Docker Compose, through GitHub
Actions on Linux, and through a live deployment on Oracle Cloud Infrastructure.

AWS S3 integration has been tested using Moto. Deployment against live AWS
infrastructure has not yet been verified.

The default Docker Compose configuration is intended for local execution.
The public-demo configuration adds security controls for anonymous
engineering demonstrations.

The project is an engineering portfolio system and is not intended
to provide a fully hardened production multi-tenant service.

## Author

**Mohammad Abd El Rahman**

B.Sc. in Computer Science and Mathematics — The Hebrew University of Jerusalem

[GitHub](https://github.com/mohamed-rahmen) |
[LinkedIn](https://www.linkedin.com/in/mohamed-abd-alrahmen/)
