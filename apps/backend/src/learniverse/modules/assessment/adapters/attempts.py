"""Answers of children, in PostgreSQL. It hides the rows of others by itself."""

from uuid import UUID

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.assessment.adapters.transactions import Begin
from learniverse.modules.assessment.domain import Answers, Attempt, Explanation

OBSERVED = text("""
    SELECT observation, explanation FROM assessment.attempts
    LEFT JOIN assessment.explanations USING (workspace_id, profile_id, session_id, turn)
    WHERE session_id = :session ORDER BY turn
""")
ADD = text("""
    INSERT INTO assessment.attempts (workspace_id, profile_id, session_id, turn, scene, first_parts,
        second_parts, helped, answer, observation, by_assistant)
    VALUES (iam.allowed_workspace(), iam.acting_profile(), :session, :turn, :scene, :first,
        :second, :helped, :answer, :observation, :by_assistant)
""")
EXPLAIN = text("""
    INSERT INTO assessment.explanations
        (workspace_id, profile_id, session_id, turn, explanation, by_assistant)
    VALUES (iam.allowed_workspace(), iam.acting_profile(), :session, :turn, :explanation, :by_assistant)
""")


class PostgresAttempts:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def of(self, actor: Actor, session: UUID) -> Answers:
        async with self._begin(actor) as connection:
            found = (await connection.execute(OBSERVED, {"session": session})).all()
        return Answers([row.observation for row in found], found[-1].explanation if found else None)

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

    async def explain(self, actor: Actor, session: UUID, turn: int, explanation: Explanation) -> None:
        said = {"session": session, "turn": turn, "explanation": explanation}
        async with self._begin(actor) as connection:
            await connection.execute(EXPLAIN, said | {"by_assistant": actor.by_assistant})
