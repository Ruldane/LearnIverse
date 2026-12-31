"""Lessons in PostgreSQL. It hides the rows of others by itself."""

from uuid import UUID

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.tutoring.adapters.transactions import Begin

# In one statement: two pages that start at the same moment receive the same lesson.
OPEN = text("""
    INSERT INTO tutor.sessions (workspace_id, profile_id, lesson, lesson_version)
    SELECT workspace_id, id, 'unit_fractions', 1 FROM learn.profiles WHERE id = iam.acting_profile()
    ON CONFLICT (workspace_id, profile_id) WHERE ended_at IS NULL DO UPDATE SET ended_at = NULL
    RETURNING id
""")
# From the profile: no row for an adult, or for a profile that is out of reach.
LATEST = text("""
    SELECT (SELECT id FROM tutor.sessions ORDER BY ended_at DESC NULLS FIRST LIMIT 1) AS session
    FROM learn.profiles WHERE id = iam.acting_profile()
""")
HOLD = text("SELECT 1 FROM tutor.sessions WHERE id = :session AND ended_at IS NULL FOR UPDATE")
END = text("UPDATE tutor.sessions SET ended_at = now() WHERE id = :session")


class PostgresSessions:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def open(self, actor: Actor) -> UUID:
        async with self._begin(actor) as connection:
            opened: UUID | None = (await connection.execute(OPEN)).scalar_one_or_none()
        if opened is None:
            raise NoActiveProfile
        return opened

    async def latest(self, actor: Actor) -> UUID | None:
        async with self._begin(actor) as connection:
            row = (await connection.execute(LATEST)).one_or_none()
        if row is None:
            raise NoActiveProfile
        session: UUID | None = row.session
        return session

    async def hold(self, actor: Actor, session: UUID) -> bool:
        async with self._begin(actor) as connection:
            return (await connection.execute(HOLD, {"session": session})).one_or_none() is not None

    async def end(self, actor: Actor, session: UUID) -> None:
        async with self._begin(actor) as connection:
            await connection.execute(END, {"session": session})
