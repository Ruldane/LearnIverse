"""How a process reaches PostgreSQL. The role and its password file come from the environment."""

from collections.abc import Mapping
from pathlib import Path

from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool

CONNECT_TIMEOUT_S = 3
# A forgotten transaction or an endless query must not hold a connection or a lock for ever.
SESSION_LIMITS = "-c statement_timeout=15s -c idle_in_transaction_session_timeout=30s"


def database_url(environ: Mapping[str, str]) -> URL:
    """Stop with the name of the missing setting. The value of the password is never shown."""
    try:
        host, user = environ["DATABASE_HOST"], environ["DATABASE_USER"]
        password_file = environ["DATABASE_PASSWORD_FILE"]
    except KeyError as missing:
        raise SystemExit(f"Missing setting: {missing.args[0]}") from None
    password = Path(password_file).read_text(encoding="utf-8").strip()
    if not password:
        raise SystemExit(f"The password file is empty: {password_file}")
    name = environ.get("DATABASE_NAME", "learniverse")
    return URL.create("postgresql+psycopg", user, password, host, 5432, name)


def async_engine(url: URL) -> AsyncEngine:
    """The pool of one server process."""
    return create_async_engine(
        url,
        # Replaces connections that died with a restart of the database.
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=5,
        pool_timeout=5,
        # Values of a failed query can be about a learner. They stay out of errors and logs.
        hide_parameters=True,
        connect_args={"connect_timeout": CONNECT_TIMEOUT_S, "options": SESSION_LIMITS},
    )


def one_shot_engine(url: URL) -> Engine:
    """For a task that opens one connection, then ends. No time limit: a migration can be long."""
    return create_engine(
        url,
        poolclass=NullPool,
        hide_parameters=True,
        connect_args={"connect_timeout": CONNECT_TIMEOUT_S},
    )
