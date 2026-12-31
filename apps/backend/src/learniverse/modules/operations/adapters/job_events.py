"""The history of a job in PostgreSQL, which decides who sees it. See ADR 0018."""

from contextlib import AbstractAsyncContextManager
from typing import Protocol
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.kernel.access import Actor
from learniverse.modules.operations.domain import JobEvent, JobNews

SINCE = text("SELECT * FROM ops.follow_job(:job, :number)")


class Begin(Protocol):
    def __call__(self, actor: Actor, /) -> AbstractAsyncContextManager[AsyncConnection]: ...


class PostgresJobEvents:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def since(self, actor: Actor, job: UUID, number: int) -> JobNews | None:
        async with self._begin(actor) as connection:
            rows = (await connection.execute(SINCE, {"job": job, "number": number})).all()
        if not rows:
            return None
        events = (
            JobEvent(row.number, row.state, row.attempt, row.failure, row.happened_at)
            for row in rows
            if row.number is not None
        )
        return JobNews(rows[0].finished, tuple(events))
