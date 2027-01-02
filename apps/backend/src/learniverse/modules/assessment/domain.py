"""What a child answered, and what was observed. A fact about one answer, never about the child."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Literal
from uuid import UUID

# Not `type` statements: they would become references in the public contract.
Answer = Literal["first", "second", "unsure"]
Observation = Literal["independent_correct", "assisted_correct", "incorrect", "not_observed"]
# What the child said about a wrong answer, in their own view. Never a conclusion about them.
Explanation = Literal["bigger_number", "guess", "slip", "other"]


def observe(answer: int | str, right: int | str, *, helped: bool) -> Observation:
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

    @property
    def found(self) -> int:
        """Questions that were found, with help or without. Each one is found once at most."""
        return sum(one in ("independent_correct", "assisted_correct") for one in self.observed)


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


@dataclass(frozen=True)
class ProblemAnswer:
    """One answer to a problem: a number, or a word of its list. Never a text of the child."""

    problem: str
    # A problem can be done again: each time is another run.
    run: int
    turn: int
    question: str
    helped: bool
    answer: int | str
    observation: Observation


@dataclass(frozen=True)
class Run:
    """What was observed in one run of a problem, in the order of the answers."""

    number: int
    observed: Sequence[Observation] = ()


@dataclass(frozen=True)
class GivenProblemAnswer:
    """As it was given, for an adult. A number is written as one."""

    question: str
    helped: bool
    answer: str
    observation: Observation
    by_assistant: bool


@dataclass(frozen=True)
class GivenRun:
    """The names can come from another release."""

    problem: str
    started_at: datetime
    answers: Sequence[GivenProblemAnswer]


@dataclass(frozen=True)
class Finished:
    """One lesson on a skill, by its day. `reached`: the last questions were found without help."""

    on: date
    reached: bool


@dataclass(frozen=True)
class Memory:
    """Of one skill. Days and answers, never a level."""

    state: Literal["found_once", "still_there", "to_see_again"]
    # Days on which it was found without help, each one after the wait of the one before.
    days: int
    again_on: date


# In days, longer each time. Our choice: no teacher has checked them, see ADR 0051.
WAITS = (2, 7, 21, 60)


def remembered(lessons: Iterable[Finished]) -> Memory | None:
    """The oldest first. Computed each time: nothing of it is kept."""
    memory = None
    for lesson in lessons:
        if not lesson.reached:
            memory = Memory("to_see_again", 0, lesson.on + timedelta(days=1))
        elif memory is None or memory.days == 0:
            memory = Memory("found_once", 1, lesson.on + timedelta(days=WAITS[0]))
        elif lesson.on >= memory.again_on:
            wait = WAITS[min(memory.days, len(WAITS) - 1)]
            memory = Memory("still_there", memory.days + 1, lesson.on + timedelta(days=wait))
    return memory
