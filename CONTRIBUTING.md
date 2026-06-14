# Contributing to Ticketing System

Thank you for contributing! Please follow these simple guidelines to develop and submit changes:

## Development Workflow

### 1. Local Setup

- Copy `.env.example` to `.env` and configure credentials.
- Launch the containerized stack:

```bash
docker compose up -d --build
```

### 2. Backend (FastAPI & aiogram Bot)

- Python code is stored under `backend/`.
- To build or run locally without Docker:

```bash
cd backend
uv run uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend (React + Vite)

- React components live under `frontend/src/`.
- To build or run locally without Docker:

```bash
cd frontend
npm install
npm run dev
```

## Pull Request Guidelines

- **Clean Commits**: Keep conventinal commits atomic and descriptive.
- **PR Description**: Include a brief markdown file describing what has been implemented, how to test it, and any updated credentials/environment variables.
