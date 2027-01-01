"""One written lesson, for who may read it. PostgreSQL decides, by the rules of `content.lesson_drafts`."""

from uuid import UUID

from pydantic import TypeAdapter
from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.lessons.adapters.transactions import Begin
from learniverse.modules.lessons.domain import Accepted

# The rules of the table say the same. Here it finds the index.
CURRENT = text("""
    SELECT id FROM content.lesson_drafts
    WHERE profile_id = iam.acting_profile() AND decision = 'accepted'
""")
ONE = text(
    "SELECT id, language, lesson, model FROM content.lesson_drafts WHERE id = :draft AND lesson IS NOT NULL"
)
TOLD = TypeAdapter(Accepted)


class PostgresAcceptedLessons:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def current(self, actor: Actor) -> UUID | None:
        async with self._begin(actor) as connection:
            found: UUID | None = (await connection.execute(CURRENT)).scalar_one_or_none()
        return found

    async def of(self, actor: Actor, draft: UUID) -> Accepted | None:
        async with self._begin(actor) as connection:
            row = (await connection.execute(ONE, {"draft": draft})).mappings().one_or_none()
        return TOLD.validate_python(dict(row)) if row else None
