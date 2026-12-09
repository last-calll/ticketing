# Use the official Python image matching your pyproject.toml requirements
FROM python:3.14-slim-bookworm AS base

# 1. Setup environment variables
# UV_COMPILE_BYTECODE: speed up startup by pre-compiling
# PYTHONUNBUFFERED: Ensure logs are printed immediately
# UV_LINK_MODE: Use 'copy' instead of 'hardlink' to avoid issues with some filesystems
ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# 2. Install uv using the official managed binary
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# 3. Copy only dependency files first to leverage Docker layer caching
COPY pyproject.toml uv.lock ./

# 4. Install dependencies 
# We use --frozen to ensure the lockfile isn't changed during build
# --no-install-project stops uv from trying to install the local package yet
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

# --- Development Stage ---
FROM base AS dev

# 5. Copy the rest of the application
COPY . .

# 6. Sync the project (installs the local package in editable mode)
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen

# 7. Ensure the virtual environment's binaries are on the PATH
ENV PATH="/app/.venv/bin:$PATH"

# 8. Run with hot-reloading enabled for development
# Using --proxy-headers if you ever put this behind Nginx/Traefik
CMD ["uv", "run", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

FROM base AS prod
COPY . .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev
ENV PATH="/app/.venv/bin:$PATH"
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
