"""Jobs in PostgreSQL. The application reaches them through functions only, see ADR 0016."""

from collections.abc import Awaitable, Callable, Sequence
from contextlib import AbstractAsyncContextManager
from typing import Protocol

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.kernel.access import Actor
from learniverse.modules.operations.domain import Job

CLAIM = text("SELECT * FROM ops.claim_job(:kinds, :lease)")
HOLD = text("SELECT ops.hold_job(:id, :attempt, :lease)")
FINISH = text("SELECT ops.finish_job(:id, :attempt)")
GIVE_UP = text("SELECT ops.give_up_job(:id, :attempt, :failure, :retry_in)")

# Writes on the connection that it receives, as the person who asked.
type Effect = Callable[[AsyncConnection], Awaitable[None]]


class Begin(Protocol):
    def __call__(self, actor: Actor | None = None, /) -> AbstractAsyncContextManager[AsyncConnection]: ...


class PostgresJobs:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def claim(self, kinds: Sequence[str], lease: float) -> Job | None:
        async with self._begin() as connection:
            found = await connection.execute(CLAIM, {"kinds": list(kinds), "lease": lease})
            row = found.one_or_none()
        if row is None:
            return None
        return Job(
            row.id, Actor(row.user_id, row.workspace_id, row.profile_id), row.kind, row.target, row.attempt
        )

    async def hold(self, job: Job, lease: float) -> bool:
        async with self._begin(job.actor) as connection:
            held = await connection.execute(HOLD, {"id": job.id, "attempt": job.attempt, "lease": lease})
            return bool(held.scalar_one())

    async def finish(self, job: Job, effect: Effect) -> bool:
        async with self._begin(job.actor) as connection:
            # First: it locks the job until the effect is written, or refuses before anything is.
            finished = await connection.execute(FINISH, {"id": job.id, "attempt": job.attempt})
            if not finished.scalar_one():
                return False
            await effect(connection)
        return True

    async def give_up(self, job: Job, failure: str, retry_in: float | None) -> None:
        told = {"id": job.id, "attempt": job.attempt, "failure": failure, "retry_in": retry_in}
        async with self._begin() as connection:
            await connection.execute(GIVE_UP, told)
