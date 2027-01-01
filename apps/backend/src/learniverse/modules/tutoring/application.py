"""Where a child is in a lesson, and what an adult reads about the last ones.

A place is computed again each time from the answers, and from the help that was asked.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.assessment.public import GivenAnswer, GivenAnswers, Observation
from learniverse.modules.lessons.public import UNIT_FRACTIONS, Accepted, AcceptedLessons, Part, Question
from learniverse.modules.tutoring.ports import PastSession, PastSessions, Session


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
    """None when an adult took this lesson back."""
    if session.draft is None:
        return Taught(UNIT_FRACTIONS)
    accepted = await lessons.of(actor, session.draft)
    return Taught(accepted.lesson.parts, accepted) if accepted else None


@dataclass(frozen=True)
class LessonRecord:
    """Facts for an adult, and no conclusion."""

    started_at: datetime
    # The same words as the page of the child.
    state: Literal["asking", "done", "to_see_again"]
    answers: Sequence[GivenAnswer]


class LessonRecords:
    """The caller checks before that the child is in the family of this adult."""

    def __init__(self, sessions: PastSessions, answers: GivenAnswers) -> None:
        self._sessions = sessions
        self._answers = answers

    async def of(self, actor: Actor, profile_id: UUID) -> list[LessonRecord]:
        """The last ones, the newest first."""
        past = await self._sessions.last_of(actor, profile_id)
        given = await self._answers.of_sessions(actor, profile_id, [one.session.id for one in past])
        return [_record(one, given.get(one.session.id, ())) for one in past]


def _record(past: PastSession, answers: Sequence[GivenAnswer]) -> LessonRecord:
    session = past.session
    place = place_after(UNIT_FRACTIONS, [one.observation for one in answers], session.help_turn)
    # One that another release ended does not wait for an answer, even when a question is left.
    waits = place.question is not None and not session.ended
    state: Literal["asking", "done", "to_see_again"] = "done" if place.reached else "to_see_again"
    return LessonRecord(past.started_at, "asking" if waits else state, answers)
