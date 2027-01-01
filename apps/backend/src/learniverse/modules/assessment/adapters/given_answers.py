"""Answers of a child, for an adult or this child. PostgreSQL checks who, each query names the child."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.assessment.adapters.transactions import Begin
from learniverse.modules.assessment.domain import GivenAnswer

GIVEN = text("""
    SELECT session_id, first_parts, second_parts, helped, answer, observation, explanation,
           a.by_assistant OR coalesce(e.by_assistant, false) AS by_assistant
    FROM assessment.attempts a
    LEFT JOIN assessment.explanations e USING (workspace_id, profile_id, session_id, turn)
    WHERE profile_id = :profile_id AND session_id = ANY (:sessions) ORDER BY session_id, turn
""")


class PostgresGivenAnswers:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def of_sessions(
        self, actor: Actor, profile_id: UUID, sessions: Sequence[UUID]
    ) -> dict[UUID, list[GivenAnswer]]:
        asked = {"profile_id": profile_id, "sessions": list(sessions)}
        found: dict[UUID, list[GivenAnswer]] = {}
        async with self._begin(actor) as connection:
            for row in await connection.execute(GIVEN, asked):
                found.setdefault(row.session_id, []).append(
                    GivenAnswer(
                        first=row.first_parts,
                        second=row.second_parts,
                        helped=row.helped,
                        answer=row.answer,
                        observation=row.observation,
                        explanation=row.explanation,
                        by_assistant=row.by_assistant,
                    )
                )
        return found
