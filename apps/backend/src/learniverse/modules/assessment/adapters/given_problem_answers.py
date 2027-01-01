"""Answers of a child to problems, for an adult. PostgreSQL checks who, the query names the child."""

from itertools import groupby
from uuid import UUID

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.assessment.adapters.transactions import Begin
from learniverse.modules.assessment.domain import GivenProblemAnswer, GivenRun

LAST = text("""
    WITH last AS (
        SELECT problem, run, min(answered_at) AS started_at FROM assessment.problem_answers
        WHERE profile_id = :profile_id GROUP BY problem, run ORDER BY started_at DESC LIMIT 5
    )
    SELECT problem, run, started_at, question, helped, answer, observation, by_assistant
    FROM last JOIN assessment.problem_answers USING (problem, run)
    WHERE profile_id = :profile_id ORDER BY started_at DESC, problem, run, turn
""")


class PostgresGivenProblemAnswers:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def last_runs(self, actor: Actor, profile_id: UUID) -> list[GivenRun]:
        async with self._begin(actor) as connection:
            rows = (await connection.execute(LAST, {"profile_id": profile_id})).all()
        return [
            GivenRun(
                problem,
                started_at,
                [
                    GivenProblemAnswer(
                        one.question, one.helped, one.answer, one.observation, one.by_assistant
                    )
                    for one in answers
                ],
            )
            for (problem, _, started_at), answers in groupby(
                rows, key=lambda row: (row.problem, row.run, row.started_at)
            )
        ]
