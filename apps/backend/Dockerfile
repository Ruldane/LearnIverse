# Two images from one lockfile: `runtime` for every Python process, `checks` for its tests.
FROM ghcr.io/astral-sh/uv:0.13.7-python3.13-trixie-slim@sha256:6ff812e34a0e14b4b8bc9ddf25e77b3e16bac6e0c4d9b67641f40366fa382d4c AS dependencies
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
WORKDIR /app
COPY pyproject.toml uv.lock ./
# Bytecode is compiled here because the running container cannot write it.
RUN uv sync --frozen --no-dev --compile-bytecode

FROM dependencies AS dev-dependencies
RUN uv sync --frozen

FROM python:3.13-slim@sha256:2d44738ebf4ce5f63b9d9ea871e9c7cfdc0426f7b0c97cac915fd88ded1d86bb AS base
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/src PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN useradd --uid 1000 --create-home app
WORKDIR /app

FROM base AS checks
ENV MYPY_CACHE_DIR=/tmp/mypy
COPY --from=dev-dependencies /app/.venv .venv
COPY pyproject.toml ./
COPY src src
COPY migrations migrations
COPY tests tests
USER app
CMD ["sh", "-c", "mypy && pytest"]

FROM base AS runtime
COPY --from=dependencies /app/.venv .venv
COPY src src
COPY migrations migrations
USER app
