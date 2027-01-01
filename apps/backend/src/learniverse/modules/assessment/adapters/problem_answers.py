"""What children answered to problems, in PostgreSQL. It hides the rows of others by itself."""

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.modules.assessment.adapters.transactions import Begin
from learniverse.modules.assessment.domain import ProblemAnswer, Run

LAST = text("""
    SELECT run, observation FROM assessment.problem_answers
    WHERE problem = :problem AND run = (
        SELECT max(run) FROM assessment.problem_answers WHERE problem = :problem
    ) ORDER BY turn
""")
# Two answers to one question: the second one waits for the first, then counts for nothing.
ADD = text("""
    INSERT INTO assessment.problem_answers (workspace_id, profile_id, problem, run, turn, question, helped,
        answer, observation, by_assistant)
    VALUES (iam.allowed_workspace(), iam.acting_profile(), :problem, :run, :turn, :question, :helped,
        :answer, :observation, :by_assistant)
    ON CONFLICT DO NOTHING RETURNING turn
""")


class PostgresProblemAnswers:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def last_run(self, actor: Actor, problem: str) -> Run:
        async with self._begin(actor) as connection:
            found = (await connection.execute(LAST, {"problem": problem})).all()
        return Run(found[0].run, [row.observation for row in found]) if found else Run(1, [])

    async def add(self, actor: Actor, answer: ProblemAnswer) -> bool:
        said = {
            "problem": answer.problem,
            "run": answer.run,
            "turn": answer.turn,
            "question": answer.question,
            "helped": answer.helped,
            "answer": str(answer.answer),
            "observation": answer.observation,
            # An application can send anything: this answer proves less about the child.
            "by_assistant": actor.by_assistant,
        }
        async with self._begin(actor) as connection:
            return (await connection.execute(ADD, said)).one_or_none() is not None
