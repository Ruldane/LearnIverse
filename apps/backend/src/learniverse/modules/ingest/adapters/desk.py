"""What the role of the worker reaches: two functions, and only for the job that it holds. See ADR 0028."""

from collections.abc import Awaitable, Callable
from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.kernel.access import Actor
from learniverse.modules.ingest.adapters.transactions import Begin
from learniverse.modules.ingest.domain.documents import Kind
from learniverse.modules.ingest.domain.readings import Line

OPEN = text("SELECT kind, content FROM content.open_document(:job, :attempt)")
WRITE = text("SELECT content.write_reading(:job, cast(:pages AS jsonb))")
PAGES = TypeAdapter(list[list[Line]])


class PostgresDesk:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def open(self, actor: Actor, job_id: UUID, attempt: int) -> tuple[Kind, bytes] | None:
        async with self._begin(actor) as connection:
            row = (await connection.execute(OPEN, {"job": job_id, "attempt": attempt})).one_or_none()
            return (row.kind, row.content) if row else None

    def writing(
        self, job_id: UUID, pages: list[list[Line]], gone: Exception
    ) -> Callable[[AsyncConnection], Awaitable[None]]:
        told = {"job": job_id, "pages": PAGES.dump_json(pages).decode()}

        async def write(connection: AsyncConnection) -> None:
            if not (await connection.execute(WRITE, told)).scalar_one():
                # The transaction is undone: the job is not completed either.
                raise gone

        return write
