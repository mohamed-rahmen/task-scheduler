# TaskFlow Frontend

Interactive React and TypeScript dashboard for the TaskFlow
distributed task scheduling and adaptive execution engine.

## Features

- Live system monitoring and automatic job polling.
- Multi-image drag-and-drop uploads.
- Job search, status filtering, and processing progress.
- Interactive job inspection and downloadable results.
- Execution performance visualization.
- Responsive light and dark themes with persistent preferences.
- Accessible controls and reduced-motion support.

## Docker Deployment

From the project root:

```bash
docker compose up --build -d --scale worker=2
```

Open http://localhost:8080.

The production frontend is built using Node.js and served
by an unprivileged Nginx container.

## Local Development

With the backend running, execute from the frontend directory:

```bash
npm ci
npm run dev
```

Open http://localhost:5173.

## Quality Checks

```bash
npm test
npm run lint
npm run build
```

The frontend includes 36 automated tests covering components,
uploads, statistics, polling, themes, performance visualization,
and job inspection.

## Author

Mohammad Abd El Rahman