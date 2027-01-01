"""Where a child is in a lesson, and what an adult reads about the last ones.

A place is computed again each time from the answers, and from the help that was asked.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Literal
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.assessment.public import (
    Finished,
    GivenAnswer,
    GivenAnswers,
    Memory,
    Observation,
    ProblemAnswers,
    Run,
    remembered,
)
from learniverse.modules.learners.public import Pace, StartingPaces
from learniverse.modules.lessons.public import (
    PROBLEMS,
    UNIT_FRACTIONS,
    WRITTEN_PATHS,
    Accepted,
    AcceptedLessons,
    ActivityName,
    Ask,
    Part,
    Question,
    Step,
    WrittenPath,
    first_in_maths,
)
from learniverse.modules.tutoring.ports import EndedSession, PastSession, PastSessions, Session


@dataclass(frozen=True)
class Place:
    # None at the end.
    question: Question | None
    helped: bool = False
    # The child asked before answering. Otherwise help comes after a difficulty.
    help_asked: bool = False
    # At the end only: every part was reached without help.
    reached: bool = False


def place_after(
    lesson: Sequence[Part], observed: Sequence[Observation], help_turn: int | None = None
) -> Place:
    """A question is asked at most twice, the second time with help. So a lesson always ends.

    `help_turn` is the last question for which the child asked for help.
    """
    asked = help_turn == len(observed) + 1
    answers = iter(observed)
    for part in lesson:
        in_a_row = 0
        for question in part.questions:
            first = next(answers, None)
            if first is None:
                return Place(question, helped=asked, help_asked=asked)
            if first == "independent_correct":
                in_a_row += 1
            else:
                in_a_row = 0
                # Right at once, with the help that was asked: another question comes.
                if first != "assisted_correct" and next(answers, None) is None:
                    return Place(question, helped=True)
            if in_a_row == part.in_a_row:
                break
        else:
            return Place(None)
    return Place(None, reached=True)


@dataclass(frozen=True)
class Taught:
    """The questions of one lesson, with the words that an adult accepted. None for the written one."""

    parts: Sequence[Part]
    accepted: Accepted | None = None


async def taught(lessons: AcceptedLessons, actor: Actor, session: Session) -> Taught | None:
    """None when an adult took this lesson back, or when a later release wrote it."""
    if session.draft is None:
        written = WRITTEN_PATHS.get(session.path)
        return Taught(written) if written else None
    accepted = await lessons.of(actor, session.draft)
    return Taught(accepted.lesson.parts, accepted) if accepted else None


class SkillMemory:
    """For an adult and one child of their family, or for this child. Computed again each time."""

    def __init__(self, sessions: PastSessions, answers: GivenAnswers) -> None:
        self._sessions = sessions
        self._answers = answers

    async def of(self, actor: Actor, profile_id: UUID) -> Memory | None:
        """None before the first finished lesson."""
        past = await self._sessions.ended_of(actor, profile_id)
        given = await self._answers.of_sessions(actor, profile_id, [one.session.id for one in past])
        finished = [_finished(one, given.get(one.session.id, ())) for one in past]
        return remembered(one for one in finished if one)

    async def next_day(self, actor: Actor) -> date | None:
        """From which day the child of this session does it again. None when nothing is remembered."""
        memory = await self.of(actor, actor.profile_id) if actor.profile_id else None
        return memory.again_on if memory else None


def path_for(pace: Pace | None, memory: Memory | None) -> WrittenPath:
    """What an adult said comes first, except a challenge just after a lesson that was too hard."""
    if pace == "rebuild" or (memory and memory.state == "to_see_again"):
        return "unit_fractions"
    found_again = memory is not None and memory.state == "still_there"
    return "unit_fractions_in_pizzas" if pace == "accelerate" or found_again else "unit_fractions"


class Starts:
    """Where the next written lesson of the child of this session starts."""

    def __init__(self, paces: StartingPaces, memory: SkillMemory) -> None:
        self._paces = paces
        self._memory = memory

    async def of(self, actor: Actor) -> WrittenPath:
        """Raise `NoActiveProfile`."""
        pace = await self._paces.of(actor, "mathematics")
        if actor.profile_id is None:
            raise NoActiveProfile
        return path_for(pace, await self._memory.of(actor, actor.profile_id))


@dataclass(frozen=True)
class LessonRecord:
    """Facts for an adult, and no conclusion."""

    started_at: datetime
    # The same words as the page of the child.
    state: Literal["asking", "done", "to_see_again"]
    answers: Sequence[GivenAnswer]


@dataclass(frozen=True)
class PractisedSkill:
    """Of one child, for an adult. Computed from their answers each time."""

    # The name that the programs use. Every lesson of today is about this one.
    skill: Literal["compare_unit_fractions"]
    state: Literal["found_once", "still_there", "to_see_again"]
    days: int
    again_on: date


class LessonRecords:
    """The caller checks before that the child is in the family of this adult."""

    def __init__(self, sessions: PastSessions, answers: GivenAnswers) -> None:
        self._sessions = sessions
        self._answers = answers
        self._memory = SkillMemory(sessions, answers)

    async def of(self, actor: Actor, profile_id: UUID) -> list[LessonRecord]:
        """The last ones, the newest first."""
        past = await self._sessions.last_of(actor, profile_id)
        given = await self._answers.of_sessions(actor, profile_id, [one.session.id for one in past])
        return [_record(one, given.get(one.session.id, ())) for one in past]

    async def skills(self, actor: Actor, profile_id: UUID) -> list[PractisedSkill]:
        """Empty before the first finished lesson."""
        memory = await self._memory.of(actor, profile_id)
        if memory is None:
            return []
        return [PractisedSkill("compare_unit_fractions", memory.state, memory.days, memory.again_on)]


# Every path has the same rows, so one of them says how any of them ended.
def _finished(past: EndedSession, answers: Sequence[GivenAnswer]) -> Finished | None:
    """None when it proves nothing: another release ended it, or an application answered."""
    place = place_after(UNIT_FRACTIONS, [one.observation for one in answers], past.session.help_turn)
    if place.question or any(one.by_assistant for one in answers):
        return None
    return Finished(past.ended_at.astimezone(UTC).date(), place.reached)


def _record(past: PastSession, answers: Sequence[GivenAnswer]) -> LessonRecord:
    session = past.session
    place = place_after(UNIT_FRACTIONS, [one.observation for one in answers], session.help_turn)
    # One that another release ended does not wait for an answer, even when a question is left.
    waits = place.question is not None and not session.ended
    state: Literal["asking", "done", "to_see_again"] = "done" if place.reached else "to_see_again"
    return LessonRecord(past.started_at, "asking" if waits else state, answers)


@dataclass(frozen=True)
class ProblemPlace:
    # The step that waits, or the one that was too hard. None when each one was found.
    step: Step | None
    # None at the end.
    ask: Ask | None
    helped: bool = False


def problem_after(steps: Sequence[Step], observed: Sequence[Observation]) -> ProblemPlace:
    """What is asked again comes with help, after one smaller question. So a problem always ends."""
    answers = iter(observed)
    for step in steps:
        first = next(answers, None)
        if first is None:
            return ProblemPlace(step, step.ask)
        if first == "independent_correct":
            continue
        # Its answer shows where the difficulty is. Right or wrong, the help comes next.
        if step.smaller and next(answers, None) is None:
            return ProblemPlace(step, step.smaller)
        second = next(answers, None)
        if second is None:
            return ProblemPlace(step, step.ask, helped=True)
        if second != "assisted_correct":
            return ProblemPlace(step, None)
    return ProblemPlace(None, None)


@dataclass(frozen=True)
class OpenProblem:
    name: ActivityName
    run: Run

    @property
    def place(self) -> ProblemPlace:
        return problem_after(PROBLEMS[self.name], self.run.observed)


class Problems:
    """The problem of the child who is learning. Nobody is told why it is this one."""

    def __init__(self, paces: StartingPaces, answers: ProblemAnswers) -> None:
        self._paces = paces
        self._answers = answers

    async def at(self, actor: Actor, *, again: bool) -> OpenProblem:
        """`again` counts only once the last run has ended. It is not kept before an answer."""
        name = first_in_maths(await self._paces.of(actor, "mathematics"))
        last = OpenProblem(name, await self._answers.last_run(actor, name))
        if again and last.place.ask is None:
            return OpenProblem(name, Run(last.run.number + 1))
        return last
