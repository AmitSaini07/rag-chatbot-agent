# syntax=docker/dockerfile:1
FROM python:3.11-slim

# Install uv (the Astral package manager) - static binary, no pip bootstrap needed.
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    PATH="/app/.venv/bin:$PATH"

# NOTE: build context for this Dockerfile is the project root (see docker-compose.yml).
# Everything below is laid out to match the root-level project structure:
#   pyproject.toml   -> project root
#   backend/src/      -> application source (copied into /app/src so it
#                         matches the "src.main:app" import path used below)
#   .env.example      -> project root (real .env is provided at runtime via
#                         docker-compose's env_file, never baked into the image)

# Install dependencies first (cached layer). No uv.lock is committed yet, so
# this resolves fresh; once a uv.lock exists at the project root, add it to
# the COPY below and switch to `uv sync --frozen` for fully reproducible,
# pinned builds.
COPY pyproject.toml ./
RUN uv sync --no-install-project --no-dev

# Now copy the application source (lives at backend/src in the repo, becomes
# /app/src in the image) and finish syncing.
COPY backend/src ./src
COPY .env.example .env.example
RUN uv sync --no-dev

# Frontend is served as static files by FastAPI (see src/main.py, which looks
# two directories up from src/ for a "frontend" folder - matches this layout).
COPY frontend /frontend

ENV STORAGE_DIR=/app/storage
RUN mkdir -p /app/storage

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

CMD ["uv", "run", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
