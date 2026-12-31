"""Answers of children, in PostgreSQL. It hides the rows of others by itself."""

from uuid import UUID

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.assessment.adapters.transactions import Begin
from learniverse.modules.assessment.domain import Attempt, Observation

OBSERVED = text("SELECT observation FROM assessment.attempts WHERE session_id = :session ORDER BY turn")
ADD = text("""
    INSERT INTO assessment.attempts (workspace_id, profile_id, session_id, turn, scene, first_parts,
        second_parts, helped, answer, observation, by_assistant)
    VALUES (iam.allowed_workspace(), iam.acting_profile(), :session, :turn, :scene, :first,
        :second, :helped, :answer, :observation, :by_assistant)
""")


class PostgresAttempts:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def of(self, actor: Actor, session: UUID) -> list[Observation]:
        async with self._begin(actor) as connection:
            found: list[Observation] = list(
                (await connection.execute(OBSERVED, {"session": session})).scalars()
            )
        return found

    async def add(self, actor: Actor, attempt: Attempt) -> None:
        said = {
            "session": attempt.session,
            "turn": attempt.turn,
            "scene": attempt.scene,
            "first": attempt.first,
            "second": attempt.second,
            "helped": attempt.helped,
            "answer": attempt.answer,
            "observation": attempt.observation,
            # An application can send anything: this answer proves less about the child.
            "by_assistant": actor.by_assistant,
        }
        async with self._begin(actor) as connection:
            await connection.execute(ADD, said)
