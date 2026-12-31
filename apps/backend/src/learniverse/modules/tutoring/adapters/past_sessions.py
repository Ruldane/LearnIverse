"""Lessons of a child, for an adult. PostgreSQL checks the family, and the query names the child."""

from uuid import UUID

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.tutoring.adapters.transactions import Begin
from learniverse.modules.tutoring.ports import PastSession, Session

LAST = text("""
    SELECT id, help_turn, started_at, ended_at IS NOT NULL AS ended FROM tutor.sessions
    WHERE profile_id = :profile_id ORDER BY started_at DESC LIMIT 5
""")


class PostgresPastSessions:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def last_of(self, actor: Actor, profile_id: UUID) -> list[PastSession]:
        async with self._begin(actor) as connection:
            rows = (await connection.execute(LAST, {"profile_id": profile_id})).all()
        return [PastSession(Session(row.id, row.help_turn, row.ended), row.started_at) for row in rows]
