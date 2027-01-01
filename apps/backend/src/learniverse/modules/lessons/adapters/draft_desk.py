"""What the role of the worker reaches here: two functions, and only for the job that it holds."""

from collections.abc import Awaitable, Callable
from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from learniverse.kernel.access import Actor
from learniverse.modules.lessons.adapters.transactions import Begin
from learniverse.modules.lessons.domain import AgreedText, Asked, Kept, Lesson

KIND = "write_lesson"
OPEN = text("SELECT language, pace, first_help, pages, recipient FROM content.open_draft(:job, :attempt)")
WRITE = text("SELECT content.keep_draft(:job, cast(:lesson AS jsonb), :model, :prompt)")
LESSON = TypeAdapter(Lesson)
PAGES = TypeAdapter(tuple[AgreedText, ...] | None)


class PostgresDraftDesk:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def open(self, actor: Actor, job_id: UUID, attempt: int) -> Asked | None:
        async with self._begin(actor) as connection:
            row = (await connection.execute(OPEN, {"job": job_id, "attempt": attempt})).one_or_none()
        if row is None:
            return None
        pages = PAGES.validate_python(row.pages)
        return Asked(row.language, row.pace, row.first_help, pages, row.recipient)

    def writing(
        self, job_id: UUID, kept: Kept, gone: Exception, taken_back: Exception
    ) -> Callable[[AsyncConnection], Awaitable[None]]:
        lesson = LESSON.dump_json(kept.lesson).decode()
        told = {"job": job_id, "lesson": lesson, "model": kept.model, "prompt": kept.prompt}

        async def write(connection: AsyncConnection) -> None:
            said = (await connection.execute(WRITE, told)).scalar_one()
            if said != "written":
                # The transaction is undone: the job is not completed either.
                raise taken_back if said == "taken_back" else gone

        return write
