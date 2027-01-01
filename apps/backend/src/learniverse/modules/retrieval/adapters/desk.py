"""What the role of the worker reaches here: two functions, and only for the job that it holds."""

import json
from collections.abc import Awaitable, Callable, Sequence
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.kernel.access import Actor
from learniverse.modules.retrieval.adapters.transactions import Begin
from learniverse.modules.retrieval.domain import Meanings, Page

# The triggers of migration 0024 ask for it.
KIND = "read_meaning"
OPEN = text("SELECT reading_id, page, lines, texts FROM search.open_pages(:job, :attempt)")
WRITE = text("SELECT search.write_meaning(:job, :reading, :page, :space, cast(:passages AS jsonb))")


class PostgresDesk:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def open(self, actor: Actor, job_id: UUID, attempt: int) -> list[Page]:
        async with self._begin(actor) as connection:
            rows = (await connection.execute(OPEN, {"job": job_id, "attempt": attempt})).all()
        return [Page(row.reading_id, row.page, row.lines, row.texts) for row in rows]

    def writing(
        self, job_id: UUID, read: Sequence[tuple[Page, Meanings]]
    ) -> Callable[[AsyncConnection], Awaitable[None]]:
        told = [
            {
                "job": job_id,
                "reading": page.reading_id,
                "page": page.page,
                "space": meanings.space,
                "passages": _passages(page, meanings),
            }
            for page, meanings in read
        ]

        async def write(connection: AsyncConnection) -> None:
            for one in told:
                await connection.execute(WRITE, one)

        return write


def _passages(page: Page, meanings: Meanings) -> str:
    """With the numbers that the lines have on the page."""
    return json.dumps(
        [
            {"first": page.lines[one.first], "last": page.lines[one.last], "vector": one.vector}
            for one in meanings.passages
        ]
    )
