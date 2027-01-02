"""The server finds the question that looked wrong: the page only says its number."""

import asyncio
from uuid import UUID, uuid4

import pytest

from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.assessment.public import Attempt, Observation
from learniverse.modules.lessons.public import UNIT_FRACTIONS
from learniverse.modules.tutoring.actions.trouble_report import TroubleReportInput, trouble_report
from learniverse.modules.tutoring.application.lessons import place_after
from learniverse.modules.tutoring.public import Session, Trouble
from tests.fakes.lesson import NoDraft, OneAttemptList, OneSession

CHILD = Actor(uuid4(), uuid4(), uuid4())


class Kept:
    def __init__(self) -> None:
        self.all: list[tuple[UUID, Trouble]] = []

    async def keep(self, actor: Actor, session: UUID, trouble: Trouble) -> None:
        self.all.append((session, trouble))

    async def of_sessions(
        self, actor: Actor, profile_id: UUID, sessions: object
    ) -> dict[UUID, list[Trouble]]:
        return {}


class NoChild(OneSession):
    async def latest(self, actor: Actor) -> Session | None:
        raise NoActiveProfile


def report(
    turn: int, *observed: Observation, ended: bool = False, draft: UUID | None = None, other: bool = False
) -> list[tuple[int, int, int, str]]:
    async def story() -> list[tuple[int, int, int, str]]:
        sessions, attempts, kept = OneSession(), OneAttemptList(), Kept()
        session = await sessions.open(CHILD, draft, "unit_fractions")
        for number, one in enumerate(observed, 1):
            attempt = Attempt(session.id, number, "strips", 3, 6, False, "first", one)
            await attempts.add(CHILD, attempt)
        if ended:
            await sessions.end(CHILD, session.id)
        asked = TroubleReportInput(
            session_id=uuid4() if other else session.id, turn=turn, what="drawing", request_id=uuid4()
        )
        said = await trouble_report(sessions, attempts, NoDraft(), kept).handler(CHILD, asked)
        assert said.kept
        assert [one for one, _ in kept.all] == [session.id]
        return [(one.turn, one.first, one.second, one.what) for _, one in kept.all]

    return asyncio.run(story())


def test_the_question_that_is_asked_and_those_before() -> None:
    assert report(1) == [(1, 3, 6, "drawing")]
    # After a mistake, the same question comes back with help.
    assert report(2, "incorrect") == [(2, 3, 6, "drawing")]
    found: list[Observation] = ["independent_correct"]
    [(_, *second, _)] = report(2, *found)
    assert second != [3, 6]
    assert report(1, *found) == [(1, 3, 6, "drawing")]


def test_a_lesson_that_ended_can_still_be_said_wrong() -> None:
    assert report(1, "incorrect", "incorrect", ended=True) == [(1, 3, 6, "drawing")]


@pytest.mark.parametrize("turn", [3, 20])
def test_a_question_that_did_not_come_is_refused(turn: int) -> None:
    with pytest.raises(ActionRefused, match="question_changed"):
        report(turn, "independent_correct")


def test_after_the_last_answer_there_is_no_question() -> None:
    found: list[Observation] = []
    while place_after(UNIT_FRACTIONS, found).question:
        found.append("independent_correct")
    assert report(len(found), *found, ended=True)
    with pytest.raises(ActionRefused, match="question_changed"):
        report(len(found) + 1, *found, ended=True)


def test_another_lesson_or_one_that_was_taken_back_is_refused() -> None:
    with pytest.raises(ActionRefused, match="question_changed"):
        report(1, other=True)
    with pytest.raises(ActionRefused, match="question_changed"):
        report(1, draft=uuid4())


def test_without_a_lesson_and_without_a_child() -> None:
    asked = TroubleReportInput(session_id=uuid4(), turn=1, what="words", request_id=uuid4())
    for sessions, refusal in ((OneSession(), "question_changed"), (NoChild(), "no_active_profile")):

        async def story(sessions: OneSession = sessions) -> None:
            await trouble_report(sessions, OneAttemptList(), NoDraft(), Kept()).handler(CHILD, asked)

        with pytest.raises(ActionRefused, match=refusal):
            asyncio.run(story())
