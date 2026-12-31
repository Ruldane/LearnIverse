"""What a child answered, and what was observed. A fact about one answer, never about the child."""

from dataclasses import dataclass
from typing import Literal
from uuid import UUID

# Not `type` statements: they would become references in the public contract.
Answer = Literal["first", "second", "unsure"]
Observation = Literal["independent_correct", "assisted_correct", "incorrect", "not_observed"]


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
