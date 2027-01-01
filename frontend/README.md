# TaskFlow Frontend

React and TypeScript dashboard for the TaskFlow
distributed task scheduling and adaptive execution engine.

## Features

- Live system monitoring and job statistics.
- Automatic job polling.
- Multi-image drag-and-drop uploads.
- Job search, status filtering, and processing progress.
- Downloadable processing results.
- Responsive dark interface.

## Development

Start the backend using Docker Compose from the
project root, following the main README instructions.

From the frontend directory:

```bash
npm ci
npm run dev
```

Open http://localhost:5173.

The Vite development proxy forwards `/api` requests
to the backend at `http://127.0.0.1:8000`.

## Quality Checks

```bash
npm test
npm run lint
npm run build
```

The frontend includes 24 automated tests covering
components, uploads, statistics, and dashboard polling.

## Author

Mohammad Abd El Rahman