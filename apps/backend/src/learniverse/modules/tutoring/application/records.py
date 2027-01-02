"""What an adult reads about what a child did. The caller checks before that the child is in their family."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.assessment.public import (
    GivenAnswer,
    GivenAnswers,
    GivenProblemAnswers,
    GivenRun,
    Observation,
)
from learniverse.modules.lessons.public import PROBLEMS, UNIT_FRACTIONS, ProblemTexts
from learniverse.modules.tutoring.application.lessons import SkillMemory, place_after
from learniverse.modules.tutoring.application.problems import problem_after
from learniverse.modules.tutoring.ports import PastSession, PastSessions, Trouble, Troubles


@dataclass(frozen=True)
class LessonRecord:
    """Facts for an adult, and no conclusion."""

    started_at: datetime
    # The same words as the page of the child.
    state: Literal["asking", "done", "to_see_again"]
    answers: Sequence[GivenAnswer]
    # What looked wrong to the child. It is about the page, never about them.
    troubles: Sequence[Trouble]


@dataclass(frozen=True)
class PractisedSkill:
    """Of one child, for an adult. Computed from their answers each time."""

    # The name that the programs use. Every lesson of today is about this one.
    skill: Literal["compare_unit_fractions"]
    state: Literal["found_once", "still_there", "to_see_again"]
    days: int
    again_on: date


@dataclass(frozen=True)
class ProblemReply:
    """What the child was asked, and what they said, with the words that they had in front of them."""

    statement: str
    ask: str
    # None: the child did not know.
    said: str | None
    helped: bool
    observation: Observation
    by_assistant: bool


@dataclass(frozen=True)
class ProblemRecord:
    """One run of a problem, for an adult. Facts, and no conclusion."""

    started_at: datetime
    state: Literal["asking", "done", "to_see_again"]
    answers: Sequence[ProblemReply]


class LessonRecords:
    def __init__(self, sessions: PastSessions, answers: GivenAnswers, troubles: Troubles) -> None:
        self._sessions = sessions
        self._answers = answers
        self._troubles = troubles
        self._memory = SkillMemory(sessions, answers)

    async def of(self, actor: Actor, profile_id: UUID) -> list[LessonRecord]:
        """The last ones, the newest first."""
        past = await self._sessions.last_of(actor, profile_id)
        which = [one.session.id for one in past]
        given = await self._answers.of_sessions(actor, profile_id, which)
        said = await self._troubles.of_sessions(actor, profile_id, which)
        return [_record(one, given.get(one.session.id, ()), said.get(one.session.id, ())) for one in past]

    async def skills(self, actor: Actor, profile_id: UUID) -> list[PractisedSkill]:
        """Empty before the first finished lesson."""
        memory = await self._memory.of(actor, profile_id)
        if memory is None:
            return []
        return [PractisedSkill("compare_unit_fractions", memory.state, memory.days, memory.again_on)]


def _record(past: PastSession, answers: Sequence[GivenAnswer], troubles: Sequence[Trouble]) -> LessonRecord:
    session = past.session
    place = place_after(UNIT_FRACTIONS, [one.observation for one in answers], session.help_turn)
    # One that another release ended does not wait for an answer, even when a question is left.
    waits = place.question is not None and not session.ended
    state: Literal["asking", "done", "to_see_again"] = "done" if place.reached else "to_see_again"
    return LessonRecord(past.started_at, "asking" if waits else state, answers, troubles)


class ProblemRecords:
    def __init__(self, answers: GivenProblemAnswers, texts: ProblemTexts) -> None:
        self._answers = answers
        self._texts = texts

    async def of(self, actor: Actor, profile_id: UUID, language: Language) -> list[ProblemRecord]:
        """The last runs, the newest first. One that this release cannot put into words is left out."""
        runs = await self._answers.last_runs(actor, profile_id)
        return [record for one in runs if (record := self._record(one, language))]

    def _record(self, run: GivenRun, language: Language) -> ProblemRecord | None:
        steps = next((steps for name, steps in PROBLEMS.items() if name == run.problem), ())
        asked = {ask.name: (step, ask) for step in steps for ask in (step.ask, step.smaller) if ask}
        if any(one.question not in asked for one in run.answers):
            return None
        place = problem_after(steps, [one.observation for one in run.answers])
        replies = []
        for one in run.answers:
            step, ask = asked[one.question]
            choice = next((name for name in ask.choices if name == one.answer), None)
            words = self._texts.choice(choice, language) if choice else one.answer
            said = None if one.answer == "unsure" else words
            story = self._texts.story(step, language)
            reply = (story, self._texts.ask(ask, language), said, one.helped, one.observation)
            replies.append(ProblemReply(*reply, one.by_assistant))
        ended: Literal["done", "to_see_again"] = "to_see_again" if place.step else "done"
        return ProblemRecord(run.started_at, "asking" if place.ask else ended, replies)
