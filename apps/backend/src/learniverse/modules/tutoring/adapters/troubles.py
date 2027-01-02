"""What looked wrong to a child, in PostgreSQL. It checks who, and each query of an adult names the child."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.tutoring.adapters.transactions import Begin
from learniverse.modules.tutoring.ports import Trouble

# From the lesson: no row for an adult, or for a lesson that is not theirs.
KEEP = text("""
    INSERT INTO tutor.troubles (workspace_id, profile_id, session_id, turn, what, first_parts, second_parts)
    SELECT workspace_id, profile_id, id, :turn, :what, :first, :second FROM tutor.sessions
    WHERE id = :session AND profile_id = iam.acting_profile()
    ON CONFLICT DO NOTHING
""")
SAID = text("""
    SELECT session_id, turn, first_parts, second_parts, what FROM tutor.troubles
    WHERE profile_id = :profile_id AND session_id = ANY (:sessions) ORDER BY session_id, turn, what
""")


class PostgresTroubles:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def keep(self, actor: Actor, session: UUID, trouble: Trouble) -> None:
        asked = {
            "session": session,
            "turn": trouble.turn,
            "what": trouble.what,
            "first": trouble.first,
            "second": trouble.second,
        }
        async with self._begin(actor) as connection:
            await connection.execute(KEEP, asked)

    async def of_sessions(
        self, actor: Actor, profile_id: UUID, sessions: Sequence[UUID]
    ) -> dict[UUID, list[Trouble]]:
        asked = {"profile_id": profile_id, "sessions": list(sessions)}
        found: dict[UUID, list[Trouble]] = {}
        async with self._begin(actor) as connection:
            for row in await connection.execute(SAID, asked):
                trouble = Trouble(row.turn, row.first_parts, row.second_parts, row.what)
                found.setdefault(row.session_id, []).append(trouble)
        return found
