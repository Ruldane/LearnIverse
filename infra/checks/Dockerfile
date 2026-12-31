# Offline image for repository checks. It carries tools only, never project code or .git.
FROM python:3.13-slim@sha256:2d44738ebf4ce5f63b9d9ea871e9c7cfdc0426f7b0c97cac915fd88ded1d86bb

RUN apt-get update \
    && apt-get install --yes --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* \
    && git config --system --add safe.directory /repo

COPY requirements.txt /opt/checks/requirements.txt
RUN pip install --no-cache-dir --no-deps --require-hashes -r /opt/checks/requirements.txt

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    RUFF_CACHE_DIR=/tmp/ruff \
    MYPY_CACHE_DIR=/tmp/mypy

RUN useradd --uid 1000 --create-home checks
USER checks
WORKDIR /repo
ENTRYPOINT ["python", "-m", "scripts.checks"]
CMD ["all"]
