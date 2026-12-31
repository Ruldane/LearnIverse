"""HTTP process of the application."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from learniverse.adapters.postgres.connection import async_engine, database_url
from learniverse.adapters.postgres.readiness import schema_is_ready
from learniverse.transports.http import health


def create_app(is_ready: health.Probe) -> FastAPI:
    # The schema is generated into contracts/, never served by the running process.
    app = FastAPI(title="Learniverse API", openapi_url=None)
    app.include_router(health.create_router(is_ready))
    return app


def from_environment() -> FastAPI:
    """Starts even when the database is down: the probe says so, and the process recovers alone."""
    engine = async_engine(database_url(os.environ))

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await engine.dispose()

    app = create_app(lambda: schema_is_ready(engine))
    app.router.lifespan_context = lifespan
    return app
