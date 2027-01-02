# Tells which answer a child said. Nothing of the backend is in this image: no password, no address, no database.
FROM ghcr.io/astral-sh/uv:0.13.7-python3.13-trixie-slim@sha256:6ff812e34a0e14b4b8bc9ddf25e77b3e16bac6e0c4d9b67641f40366fa382d4c AS dependencies
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --compile-bytecode

FROM dependencies AS dev-dependencies
RUN uv sync --frozen

FROM python:3.13-slim@sha256:2d44738ebf4ce5f63b9d9ea871e9c7cfdc0426f7b0c97cac915fd88ded1d86bb AS base
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/src PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN useradd --uid 1000 --create-home app
WORKDIR /app

# The same version and digests as infra/models.lock.json: the check `unit` compares them. One changed byte stops the build.
FROM base AS models
ADD --checksum=sha256:30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498 https://huggingface.co/rhasspy/vosk-models/resolve/8e5f85a35b402c35022b5af62c101dd6a06d0219/en/vosk-model-small-en-us-0.15.zip /en.zip
ADD --checksum=sha256:cabf6180e177eb9b3a9a9d43a437bd5e549f3a7d09525e5d69a3fed787be12ad https://huggingface.co/rhasspy/vosk-models/resolve/8e5f85a35b402c35022b5af62c101dd6a06d0219/fr/vosk-model-small-fr-0.22.zip /fr.zip
RUN python -m zipfile -e /en.zip /out && python -m zipfile -e /fr.zip /out \
    && mkdir /models && mv /out/vosk-model-small-en-us-0.15 /models/en && mv /out/vosk-model-small-fr-0.22 /models/fr \
    && chmod -R a=rX /models

FROM base AS with-models
COPY --from=models /models /models

FROM with-models AS checks
ENV MYPY_CACHE_DIR=/tmp/mypy
COPY --from=dev-dependencies /app/.venv .venv
COPY pyproject.toml ./
COPY src src
COPY tests tests
USER app
CMD ["sh", "-c", "mypy && pytest"]

FROM with-models AS runtime
COPY --from=dependencies /app/.venv .venv
COPY src src
USER app
CMD ["python", "-m", "listener.server"]
