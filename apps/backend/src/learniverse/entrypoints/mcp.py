"""MCP process of the application. Assistants connect here, with a token of the sign-in service."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx2
from sqlalchemy.engine import URL
from starlette.applications import Starlette

from learniverse.adapters.oidc.assistant_tokens import OidcAssistantTokens
from learniverse.adapters.oidc.settings import IssuerSettings, issuer_settings
from learniverse.adapters.postgres.connection import async_engine, database_url
from learniverse.adapters.postgres.readiness import schema_is_ready
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.bootstrap.catalog import create_catalog
from learniverse.modules.identity.adapters.assistants import PostgresAssistants
from learniverse.modules.identity.public import AssistantAccess
from learniverse.modules.learners.adapters.profiles import PostgresProfiles
from learniverse.modules.learners.adapters.starting_paces import PostgresStartingPaces
from learniverse.modules.operations.adapters.receipts import PostgresReceipts
from learniverse.modules.operations.adapters.refusals import PostgresRefusals
from learniverse.modules.teachers.adapters.chosen import PostgresChosenTeachers
from learniverse.transports.mcp.server import PATH, create_server


def build(
    database: URL, issuer: IssuerSettings, transport: httpx2.AsyncBaseTransport | None = None
) -> Starlette:
    """Starts even when the database or the sign-in service is down, and recovers alone."""
    engine = async_engine(database)
    begin = Transactions(engine)
    tokens = OidcAssistantTokens(issuer, f"{issuer.public_url}{PATH}", transport)
    access = AssistantAccess(tokens, PostgresAssistants(begin))
    app = create_server(
        create_catalog(PostgresProfiles(begin), PostgresStartingPaces(begin), PostgresChosenTeachers(begin)),
        PostgresRefusals(begin),
        PostgresReceipts(begin),
        access.recognise,
        lambda: schema_is_ready(engine),
        issuer.public_url,
        issuer.issuer,
    )
    sessions = app.router.lifespan_context

    @asynccontextmanager
    async def lifespan(running: Starlette) -> AsyncIterator[None]:
        async with sessions(running):
            yield
        await tokens.aclose()
        await engine.dispose()

    app.router.lifespan_context = lifespan
    return app


def from_environment() -> Starlette:
    return build(database_url(os.environ), issuer_settings(os.environ))
