"""Lessons of a child, for an adult or this child. PostgreSQL checks who, each query names the child."""

from uuid import UUID

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.tutoring.adapters.transactions import Begin
from learniverse.modules.tutoring.ports import EndedSession, PastSession, Session

LAST = text("""
    SELECT id, help_turn, draft_id, lesson, started_at, ended_at IS NOT NULL AS ended FROM tutor.sessions
    WHERE profile_id = :profile_id ORDER BY started_at DESC LIMIT 5
""")
# A bound for a child who does it each day. An older day would only make a wait longer.
ENDED = text("""
    SELECT id, help_turn, ended_at FROM (
        SELECT id, help_turn, ended_at FROM tutor.sessions
        WHERE profile_id = :profile_id AND ended_at IS NOT NULL ORDER BY ended_at DESC LIMIT 50
    ) AS last ORDER BY ended_at
""")


class PostgresPastSessions:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def last_of(self, actor: Actor, profile_id: UUID) -> list[PastSession]:
        async with self._begin(actor) as connection:
            rows = (await connection.execute(LAST, {"profile_id": profile_id})).all()
        return [
            PastSession(Session(row.id, row.help_turn, row.ended, row.draft_id, row.lesson), row.started_at)
            for row in rows
        ]

    async def ended_of(self, actor: Actor, profile_id: UUID) -> list[EndedSession]:
        async with self._begin(actor) as connection:
            rows = (await connection.execute(ENDED, {"profile_id": profile_id})).all()
        return [EndedSession(Session(row.id, row.help_turn, ended=True), row.ended_at) for row in rows]
