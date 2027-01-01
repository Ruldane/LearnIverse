# Opens an address of the web. Nothing of the backend is in this image, and no library but the one of Python.
FROM ghcr.io/astral-sh/uv:0.13.7-python3.13-trixie-slim@sha256:6ff812e34a0e14b4b8bc9ddf25e77b3e16bac6e0c4d9b67641f40366fa382d4c AS dev-dependencies
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen

FROM python:3.13-slim@sha256:2d44738ebf4ce5f63b9d9ea871e9c7cfdc0426f7b0c97cac915fd88ded1d86bb AS base
# The list of who signs certificates, from the stable Debian, so a new build receives its changes.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*
ENV PYTHONPATH=/app/src PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN useradd --uid 1000 --create-home app
WORKDIR /app

FROM base AS checks
# The tests start their own program, with an invented web.
ENV MYPY_CACHE_DIR=/tmp/mypy PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/src:/app
COPY --from=dev-dependencies /app/.venv .venv
COPY pyproject.toml ./
COPY src src
COPY tests tests
USER app
CMD ["sh", "-c", "mypy && pytest"]

FROM base AS runtime
COPY src src
USER app
CMD ["python", "-m", "fetcher.server"]
