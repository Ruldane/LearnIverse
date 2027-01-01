"""The child of the session answers one question of their problem. Code judges."""

from typing import Literal

from pydantic import Field

from learniverse.actions.catalog import Action, Change
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.assessment.public import ProblemAnswer, ProblemAnswers, Run, observe
from learniverse.modules.lessons.public import Ask, ChoiceName, ProblemTexts
from learniverse.modules.tutoring.actions.problem_state import ProblemName, ProblemState, describe_problem
from learniverse.modules.tutoring.application.problems import OpenProblem, Problems

MOST = 999_999


class ProblemSubmitInput(Change):
    """What the child said, and to which question. Never whether it is right."""

    problem: ProblemName = Field(description="As given by `problem_get`.")
    run: int = Field(ge=1, le=32_767, description="As given with the question.")
    turn: int = Field(ge=1, le=20, description="As given with the question.")
    answer: int | ChoiceName | Literal["unsure"] = Field(
        description="What the child said, not your own answer: a whole number, the `id` of a choice, "
        "or `unsure`."
    )
    locale: Language = Field(description="Language of the next question.")


def _fits(answer: int | str, ask: Ask) -> bool:
    """A word is no answer to "how many", and a number is no choice. Neither is a mistake of the child."""
    if answer == "unsure":
        return True
    return answer in ask.choices if ask.choices else isinstance(answer, int) and 0 <= answer <= MOST


def problem_submit(
    problems: Problems, answers: ProblemAnswers, texts: ProblemTexts
) -> Action[ProblemSubmitInput, ProblemState]:
    async def handler(actor: Actor, asked: ProblemSubmitInput) -> ProblemState:
        # After the end, an answer can only be the first one of another run.
        at = await problems.at(actor, again=True)
        ask, observed = at.place.ask, at.run.observed
        waiting = (at.name, at.run.number, len(observed) + 1)
        if ask is None or (asked.problem, asked.run, asked.turn) != waiting:
            raise ActionRefused("question_changed")
        if not _fits(asked.answer, ask):
            raise ActionRefused("invalid_input")
        helped = at.place.helped
        observation = observe(asked.answer, ask.right, helped=helped)
        kept = await answers.add(actor, ProblemAnswer(*waiting, ask.name, helped, asked.answer, observation))
        if not kept:
            # Another answer to this question came first.
            raise ActionRefused("question_changed")
        after = OpenProblem(at.name, Run(at.run.number, [*observed, observation]))
        return describe_problem(after, texts, asked.locale)

    return Action(
        name="problem_submit",
        version=1,
        summary="Send what the child of this session answered to the question of their maths problem.",
        input_model=ProblemSubmitInput,
        output_model=ProblemState,
        required_scopes=frozenset({"practice:use"}),
        risk="write",
        consent_purposes=frozenset(),
        cost_class="free",
        supports_async=False,
        audit_kind="none",
        agent_callable=True,
        handler=handler,
    )
