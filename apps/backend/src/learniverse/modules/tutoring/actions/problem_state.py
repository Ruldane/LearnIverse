"""What the actions of a problem say about it."""

from typing import Literal

from pydantic import Field

from learniverse.actions.catalog import Contract
from learniverse.kernel.language import Language
from learniverse.modules.assessment.public import Observation
from learniverse.modules.lessons.public import ChoiceName, ProblemTexts
from learniverse.modules.tutoring.application.problems import OpenProblem

ProblemName = Literal["biscuits", "chocolate", "flour"]


class ProblemChoice(Contract):
    """One possible answer. Nothing says whether it is right."""

    id: ChoiceName = Field(description="What to send when the child says this one.")
    text: str = Field(description="What to show or read to the child, word for word.")


class DrawnPlates(Contract):
    """A fair share after one round."""

    plates: int = Field(description="Number of plates, each one with one biscuit on it.")
    beside: int = Field(description="Number of biscuits that are left beside them.")


class ProblemQuestion(Contract):
    """One thing to find. It never says which answer is right."""

    statement: str = Field(description="The story with its numbers. Give it to the child word for word.")
    ask: str = Field(description="What to find in it now, word for word.")
    choices: list[ProblemChoice] = Field(description="Empty: the answer is a whole number.")
    smaller: bool = Field(description="`true`: one part of the question before, after a difficulty with it.")
    help: str | None = Field(description="Word for word, when the question comes back. Otherwise none.")
    drawing: DrawnPlates | None = Field(description="What to draw with the help, when there is something.")


class ProblemState(Contract):
    """Where the child is in their problem. The same words as the page."""

    problem: ProblemName = Field(description="Send it back with the answer. Do not tell it to the child.")
    run: int = Field(description="Send it back with the answer. The problem can be done again.")
    turn: int = Field(description="Number of the answer that is expected.")
    state: Literal["asking", "done", "to_see_again"] = Field(
        description="`done`: each question was found. `to_see_again`: the problem ended before that."
    )
    last: Observation | None = Field(
        description="What was observed in the last answer. `not_observed`: the child did not know."
    )
    question: ProblemQuestion | None = Field(description="None when the problem has ended.")
    solution: str | None = Field(
        description="With `to_see_again` only: one way to solve it, for the child, word for word."
    )


def describe_problem(at: OpenProblem, texts: ProblemTexts, language: Language) -> ProblemState:
    step, ask = at.place.step, at.place.ask
    question = solution = None
    drawn = step.drawing if step and at.place.helped else None
    if step and ask:
        question = ProblemQuestion(
            statement=texts.story(step, language),
            ask=texts.ask(ask, language),
            choices=[ProblemChoice(id=one, text=texts.choice(one, language)) for one in ask.choices],
            smaller=ask == step.smaller,
            help=texts.help(step, language) if at.place.helped else None,
            drawing=DrawnPlates(plates=drawn.plates, beside=drawn.beside) if drawn else None,
        )
    elif step:
        solution = texts.solution(step, language)
    observed = at.run.observed
    return ProblemState(
        problem=at.name,
        run=at.run.number,
        turn=len(observed) + 1,
        state="asking" if question else "to_see_again" if solution else "done",
        last=observed[-1] if observed else None,
        question=question,
        solution=solution,
    )
