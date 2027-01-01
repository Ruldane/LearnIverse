# Gives the meaning of a text as numbers. Nothing of the backend is in this image: no password, no address, no database.
FROM ghcr.io/astral-sh/uv:0.13.7-python3.13-trixie-slim@sha256:6ff812e34a0e14b4b8bc9ddf25e77b3e16bac6e0c4d9b67641f40366fa382d4c AS dependencies
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --compile-bytecode

FROM dependencies AS dev-dependencies
RUN uv sync --frozen

# The same version and digests as infra/models.lock.json: the check `unit` compares them. One changed byte stops the build.
FROM scratch AS model
ADD --chmod=444 --checksum=sha256:f1cc44ad7faaeec47241864835473fd5403f2da94673f3f764a77ebcb0a803ec https://huggingface.co/Snowflake/snowflake-arctic-embed-m-v2.0/resolve/95c2741480856aa9666782eb4afe11959938017f/tokenizer.json /model/tokenizer.json
ADD --chmod=444 --checksum=sha256:03d923bb1850ebdccb068e2f3abd8aa43fe81c50d07d037ef103fe3d0fb78e3b https://huggingface.co/Snowflake/snowflake-arctic-embed-m-v2.0/resolve/95c2741480856aa9666782eb4afe11959938017f/onnx/model_int8.onnx /model/model.onnx

FROM python:3.13-slim@sha256:2d44738ebf4ce5f63b9d9ea871e9c7cfdc0426f7b0c97cac915fd88ded1d86bb AS base
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/src PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1
RUN useradd --uid 1000 --create-home app
WORKDIR /app
COPY --from=model /model /model

FROM base AS checks
ENV MYPY_CACHE_DIR=/tmp/mypy
COPY --from=dev-dependencies /app/.venv .venv
COPY pyproject.toml ./
COPY src src
COPY tests tests
COPY evaluation evaluation
USER app
CMD ["sh", "-c", "mypy && pytest && python -m evaluation.measure"]

FROM base AS runtime
COPY --from=dependencies /app/.venv .venv
COPY src src
USER app
CMD ["python", "-m", "encoder.server"]
