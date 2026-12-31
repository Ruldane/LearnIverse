"""How a module reaches the database: a transaction that says who acts, and in which workspace."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.exc import InterfaceError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from learniverse.kernel.errors import Unavailable

# `true` ends both values with the transaction: the next request on this connection starts from nothing.
ACT_AS = text("""
    SELECT set_config('app.user_id', :user_id, true), set_config('app.workspace_id', :workspace_id, true)
""")


class Transactions:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    @asynccontextmanager
    async def __call__(
        self, user_id: UUID | None = None, workspace_id: UUID | None = None
    ) -> AsyncIterator[AsyncConnection]:
        """`user_id` comes from a verified session, never from a request. PostgreSQL checks the workspace."""
        try:
            async with self._engine.begin() as connection:
                if user_id:
                    who = {"user_id": str(user_id), "workspace_id": str(workspace_id or "")}
                    await connection.execute(ACT_AS, who)
                yield connection
        except (OperationalError, InterfaceError, PoolTimeout, OSError) as error:
            raise Unavailable(f"database: {type(error).__name__}") from None
