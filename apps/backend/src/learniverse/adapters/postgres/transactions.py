"""How a module reaches the database: a transaction that says who acts, where, and for which child."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict

from sqlalchemy import text
from sqlalchemy.exc import InterfaceError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import Unavailable

# `true` ends the values with the transaction: the next request on this connection starts from nothing.
ACT_AS = text("""
    SELECT set_config('app.user_id', :user_id, true), set_config('app.workspace_id', :workspace_id, true),
           set_config('app.profile_id', :profile_id, true)
""")


class Transactions:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    @asynccontextmanager
    async def __call__(self, actor: Actor | None = None) -> AsyncIterator[AsyncConnection]:
        try:
            async with self._engine.begin() as connection:
                if actor:
                    who = {name: str(value or "") for name, value in asdict(actor).items()}
                    await connection.execute(ACT_AS, who)
                yield connection
        except (OperationalError, InterfaceError, PoolTimeout, OSError) as error:
            raise Unavailable(f"database: {type(error).__name__}") from None
