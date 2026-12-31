"""How a module reaches the database: a transaction that says who acts, where, and for which child."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from contextvars import ContextVar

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

# The transaction that a change shares with its receipt. Each request has its own context, so its own value.
SHARED: ContextVar[tuple[object, Actor, AsyncConnection] | None] = ContextVar("shared", default=None)


class Transactions:
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    @asynccontextmanager
    async def __call__(self, actor: Actor | None = None) -> AsyncIterator[AsyncConnection]:
        shared = SHARED.get()
        if shared and shared[0] is self:
            if shared[1] != actor:
                raise RuntimeError("somebody else inside the transaction of a change")
            yield shared[2]
            return
        try:
            async with self._engine.begin() as connection:
                if actor:
                    who = {
                        name: str(getattr(actor, name) or "")
                        for name in ("user_id", "workspace_id", "profile_id")
                    }
                    await connection.execute(ACT_AS, who)
                yield connection
        except (OperationalError, InterfaceError, PoolTimeout, OSError) as error:
            raise Unavailable(f"database: {type(error).__name__}") from None

    @asynccontextmanager
    async def together(self, actor: Actor) -> AsyncIterator[AsyncConnection]:
        """Everything opened for this person until the end joins one transaction, kept whole or not at all."""
        async with self(actor) as connection:
            before = SHARED.set((self, actor, connection))
            try:
                yield connection
            finally:
                SHARED.reset(before)
