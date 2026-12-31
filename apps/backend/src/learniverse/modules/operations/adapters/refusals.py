"""The count of the refused calls. The application adds to it and cannot read it, see ADR 0012."""

from contextlib import AbstractAsyncContextManager
from typing import Protocol

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.kernel.access import Actor

RECORD = text("SELECT ops.record_refusal(:channel, :action, :code)")


class Begin(Protocol):
    def __call__(self, actor: Actor | None, /) -> AbstractAsyncContextManager[AsyncConnection]: ...


class PostgresRefusals:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def record(self, actor: Actor | None, channel: str, action: str | None, code: str) -> None:
        async with self._begin(actor) as connection:
            await connection.execute(RECORD, {"channel": channel, "action": action, "code": code})
