"""Real PostgreSQL, prepared by the script of the application. Started by infra/compose/integration.yaml."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.pool import NullPool

from learniverse.adapters.postgres.migrations import upgrade
from tests.fakes.encoder import FakeEncoder
from tests.fakes.engine import FakeEngine
from tests.fakes.listener import FakeListener
from tests.fakes.oidc import FakeProvider
from tests.fakes.renderer import FakeRenderer
from tests.fakes.speaker import FakeSpeaker
from tests.fakes.visitor import visit

SECRETS = Path("/run/secrets")
PASSWORD_FILES = {
    "postgres": "postgres_admin_password",
    "learniverse_owner": "postgres_owner_password",
    "learniverse_app": "postgres_app_password",
    "learniverse_worker": "postgres_worker_password",
    "learniverse_identity": "postgres_identity_password",
}


def url(role: str, database: str = "learniverse") -> URL:
    password = (SECRETS / PASSWORD_FILES[role]).read_text(encoding="utf-8").strip()
    return URL.create("postgresql+psycopg", role, password, "127.0.0.1", 5432, database)


def connect(role: str, database: str = "learniverse") -> Engine:
    return create_engine(url(role, database), poolclass=NullPool)


@contextmanager
def empty_database() -> Iterator[str]:
    """Copied from the one that `roles.sql` prepared. Never migrate `learniverse` itself."""
    name = f"test_{uuid4().hex}"
    admin = connect("postgres", "postgres").execution_options(isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f"CREATE DATABASE {name} TEMPLATE learniverse OWNER learniverse_owner"))
    yield name
    with admin.connect() as connection:
        connection.execute(text(f"DROP DATABASE {name} WITH (FORCE)"))


@pytest.fixture
def database() -> Iterator[str]:
    with empty_database() as name:
        yield name


@pytest.fixture
def migrated(database: str) -> str:
    upgrade(connect("learniverse_owner", database))
    return database


@pytest.fixture
def provider() -> FakeProvider:
    return FakeProvider()


@pytest.fixture
def renderer() -> FakeRenderer:
    return FakeRenderer()


@pytest.fixture
def encoder() -> FakeEncoder:
    """Stopped, until a test says otherwise."""
    return FakeEncoder()


@pytest.fixture
def engine() -> FakeEngine:
    return FakeEngine()


@pytest.fixture
def speaker() -> FakeSpeaker:
    return FakeSpeaker()


@pytest.fixture
def listener() -> FakeListener:
    return FakeListener()


@pytest.fixture
def browser(
    migrated: str,
    provider: FakeProvider,
    renderer: FakeRenderer,
    encoder: FakeEncoder,
    engine: FakeEngine,
    speaker: FakeSpeaker,
    listener: FakeListener,
) -> Iterator[TestClient]:
    database = url("learniverse_app", migrated)
    with visit(
        database,
        provider,
        renderer=renderer,
        encoder=encoder,
        engine=engine,
        speaker=speaker,
        listener=listener,
    ) as client:
        yield client
