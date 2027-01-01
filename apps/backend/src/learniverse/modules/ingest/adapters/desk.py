"""What the role of the worker reaches: three functions, and only for the job that it holds. See ADR 0028."""

from collections.abc import Awaitable, Callable
from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.kernel.access import Actor
from learniverse.modules.ingest.adapters.transactions import Begin
from learniverse.modules.ingest.domain.documents import Kind
from learniverse.modules.ingest.domain.readings import Line, Opened

OPEN = text("SELECT kind, content FROM content.open_document(:job, :attempt)")
WRITE = text("SELECT content.write_reading(:job, cast(:pages AS jsonb))")
DRAW = text("SELECT content.write_picture(:job, :page, :content)")
PAGES = TypeAdapter(list[list[Line]])


class PostgresDesk:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def open(self, actor: Actor, job_id: UUID, attempt: int) -> tuple[Kind, bytes] | None:
        async with self._begin(actor) as connection:
            row = (await connection.execute(OPEN, {"job": job_id, "attempt": attempt})).one_or_none()
            return (row.kind, row.content) if row else None

    def writing(
        self, job_id: UUID, opened: Opened, gone: Exception
    ) -> Callable[[AsyncConnection], Awaitable[None]]:
        told = {"job": job_id, "pages": PAGES.dump_json(opened.pages).decode()}

        async def write(connection: AsyncConnection) -> None:
            # Before the text: once it is there, nothing can be added.
            for page, content in enumerate(opened.pictures):
                if content:
                    await connection.execute(DRAW, {"job": job_id, "page": page, "content": content})
            if not (await connection.execute(WRITE, told)).scalar_one():
                # The transaction is undone: the job is not completed either.
                raise gone

        return write
