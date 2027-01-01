"""Lessons in PostgreSQL. It hides the rows of others by itself."""

from typing import Any
from uuid import UUID

from sqlalchemy import Row, text

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.tutoring.adapters.transactions import Begin
from learniverse.modules.tutoring.ports import Session

# In one statement: two pages that start at the same moment receive the same lesson.
OPEN = text("""
    INSERT INTO tutor.sessions (workspace_id, profile_id, lesson, lesson_version, draft_id)
    SELECT workspace_id, id, :path, 1, cast(:draft AS uuid) FROM learn.profiles
    WHERE id = iam.acting_profile()
    ON CONFLICT (workspace_id, profile_id) WHERE ended_at IS NULL DO UPDATE SET ended_at = NULL
    RETURNING id, help_turn, draft_id, lesson, false AS ended
""")
# From the profile: no row for an adult, or for a profile that is out of reach.
LATEST = text("""
    SELECT last.id, last.help_turn, last.draft_id, last.lesson, last.ended_at IS NOT NULL AS ended
    FROM learn.profiles
    LEFT JOIN (
        SELECT id, help_turn, draft_id, lesson, ended_at FROM tutor.sessions
        ORDER BY ended_at DESC NULLS FIRST LIMIT 1
    ) AS last ON true
    WHERE learn.profiles.id = iam.acting_profile()
""")
HOLD = text("""
    SELECT id, help_turn, draft_id, lesson, false AS ended FROM tutor.sessions
    WHERE id = :session AND ended_at IS NULL FOR UPDATE
""")
HELP = text("UPDATE tutor.sessions SET help_turn = :turn WHERE id = :session")
END = text("UPDATE tutor.sessions SET ended_at = now() WHERE id = :session")


def _session(row: Row[Any]) -> Session:
    return Session(row.id, row.help_turn, row.ended, row.draft_id, row.lesson)


class PostgresSessions:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def open(self, actor: Actor, draft: UUID | None, path: str) -> Session:
        async with self._begin(actor) as connection:
            opened = (await connection.execute(OPEN, {"draft": draft, "path": path})).one_or_none()
        if opened is None:
            raise NoActiveProfile
        return _session(opened)

    async def latest(self, actor: Actor) -> Session | None:
        async with self._begin(actor) as connection:
            row = (await connection.execute(LATEST)).one_or_none()
        if row is None:
            raise NoActiveProfile
        return _session(row) if row.id else None

    async def hold(self, actor: Actor, session: UUID) -> Session | None:
        async with self._begin(actor) as connection:
            row = (await connection.execute(HOLD, {"session": session})).one_or_none()
        return _session(row) if row else None

    async def show_help(self, actor: Actor, session: UUID, turn: int) -> None:
        async with self._begin(actor) as connection:
            await connection.execute(HELP, {"session": session, "turn": turn})

    async def end(self, actor: Actor, session: UUID) -> None:
        async with self._begin(actor) as connection:
            await connection.execute(END, {"session": session})
