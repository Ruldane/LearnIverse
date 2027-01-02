# Says a sentence aloud. Nothing of the backend is in this image: no password, no address, no database.
FROM ghcr.io/astral-sh/uv:0.13.7-python3.13-trixie-slim@sha256:6ff812e34a0e14b4b8bc9ddf25e77b3e16bac6e0c4d9b67641f40366fa382d4c AS dependencies
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --compile-bytecode

FROM dependencies AS dev-dependencies
RUN uv sync --frozen

# The same version and digests as infra/models.lock.json: the check `unit` compares them. One changed byte stops the build.
FROM scratch AS voices
ADD --chmod=444 --checksum=sha256:2e0a55e140de672aa19b182602b407607bd2e6c35fc6020c0b1516053c02e995 https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29/en/en_GB/cori/medium/en_GB-cori-medium.onnx /voices/en.onnx
ADD --chmod=444 --checksum=sha256:7204f5ead17759278419129290e51ebb414f09f7ac6cd0e567532592956bbbac https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29/en/en_GB/cori/medium/en_GB-cori-medium.onnx.json /voices/en.onnx.json
ADD --chmod=444 --checksum=sha256:b1d946fd68d0347155fa59bce0a018924abbef3c1561181db45ca463d83963ef https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29/fr/fr_FR/siwis/medium/fr_FR-siwis-medium.onnx /voices/fr.onnx
ADD --chmod=444 --checksum=sha256:3b3efdbcdcae930c40d8255527170ec5c87bf05e510b67f53d75fd028df40f43 https://huggingface.co/rhasspy/piper-voices/resolve/8d2c956a41f53fda9e69322732b123196795ab29/fr/fr_FR/siwis/medium/fr_FR-siwis-medium.onnx.json /voices/fr.onnx.json

FROM python:3.13-slim@sha256:2d44738ebf4ce5f63b9d9ea871e9c7cfdc0426f7b0c97cac915fd88ded1d86bb AS base
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH=/app/src PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN useradd --uid 1000 --create-home app
WORKDIR /app
COPY --from=voices /voices /voices

FROM base AS checks
ENV MYPY_CACHE_DIR=/tmp/mypy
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
CMD ["python", "-m", "speaker.server"]
