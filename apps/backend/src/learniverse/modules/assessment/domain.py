"""What a child answered, and what was observed. A fact about one answer, never about the child."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

# Not `type` statements: they would become references in the public contract.
Answer = Literal["first", "second", "unsure"]
Observation = Literal["independent_correct", "assisted_correct", "incorrect", "not_observed"]
# What the child said about a wrong answer, in their own view. Never a conclusion about them.
Explanation = Literal["bigger_number", "guess", "slip", "other"]


def observe(answer: Answer, right: Answer, *, helped: bool) -> Observation:
    if answer == "unsure":
        # Saying "I don't know" is not a mistake.
        return "not_observed"
    if answer != right:
        return "incorrect"
    return "assisted_correct" if helped else "independent_correct"


@dataclass(frozen=True)
class Attempt:
    """One answer, with the question as the child saw it."""

    session: UUID
    turn: int
    scene: str
    first: int
    second: int
    helped: bool
    answer: Answer
    observation: Observation


@dataclass(frozen=True)
class Answers:
    """What was observed in a lesson, in the order of the answers."""

    observed: Sequence[Observation] = ()
    # About the last answer only.
    explanation: Explanation | None = None


@dataclass(frozen=True)
class GivenAnswer:
    """One answer as an adult of the family reads it."""

    first: int
    second: int
    # The strips were there before the answer.
    helped: bool
    answer: Answer
    observation: Observation
    # What the child said about it, in their own view.
    explanation: Explanation | None
    # The answer, or what was said about it, came from an application.
    by_assistant: bool
