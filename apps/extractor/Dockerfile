# Opens what people send. Nothing of the backend is in this image: no password, no address, no library of the database.
FROM ghcr.io/astral-sh/uv:0.13.7-python3.13-trixie-slim@sha256:6ff812e34a0e14b4b8bc9ddf25e77b3e16bac6e0c4d9b67641f40366fa382d4c AS dependencies
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --compile-bytecode

FROM dependencies AS dev-dependencies
RUN uv sync --frozen

FROM python:3.13-slim@sha256:2d44738ebf4ce5f63b9d9ea871e9c7cfdc0426f7b0c97cac915fd88ded1d86bb AS base
# From the stable Debian, so a new build receives the corrections of security. The language packs come with them.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends poppler-utils tesseract-ocr tesseract-ocr-eng tesseract-ocr-fra \
    && rm -rf /var/lib/apt/lists/*
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/src PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN useradd --uid 1000 --create-home app
WORKDIR /app

FROM base AS checks
ENV MYPY_CACHE_DIR=/tmp/mypy
# The invented pages of the tests are written with it.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
COPY --from=dev-dependencies /app/.venv .venv
COPY pyproject.toml ./
COPY src src
COPY tests tests
USER app
CMD ["sh", "-c", "mypy && pytest"]

FROM base AS runtime
COPY --from=dependencies /app/.venv .venv
COPY src src
USER app
CMD ["python", "-m", "extractor.server"]
