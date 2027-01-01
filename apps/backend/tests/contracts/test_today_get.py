"""`today_get`, without a database: what a child reads about their next lesson, and what they never read."""

import asyncio
import json
from datetime import date
from typing import Any
from uuid import UUID, uuid4

import pytest

from learniverse.actions.dispatcher import ActionRefused, Caller, Dispatcher
from learniverse.kernel.access import Actor
from learniverse.modules.learners.public import Pace
from tests.contracts.test_accepted_lesson import DRAFT
from tests.fakes.actions import Receipts, Trace
from tests.fakes.catalog import fake_catalog
from tests.fakes.lesson import NoDraft
from tests.fakes.profiles import LEO
from tests.fakes.starts import SameStart

CHILD = Actor(UUID(int=8), UUID(int=9), LEO.id)


class Child:
    def __init__(self, pace: Pace | None, accepted: NoDraft | None = None) -> None:
        catalog = fake_catalog(paces=SameStart(pace), accepted=accepted)
        self._dispatcher = Dispatcher(catalog, Trace(), Receipts())

    def ask(self, name: str, scope: str = "practice:use", **asked: Any) -> dict[str, Any]:
        caller = Caller(CHILD, frozenset({scope}), "http")
        return asyncio.run(self._dispatcher.invoke(caller, name, asked)).model_dump(mode="json")

    def start(self) -> dict[str, Any]:
        return self.ask("lesson_start", lesson="unit_fractions", locale="en", request_id=str(uuid4()))

    def finish(self) -> None:
        at = self.start()
        while at["question"]:
            asked = {"session_id": at["session_id"], "turn": at["turn"], "answer": "unsure", "locale": "en"}
            at = self.ask("attempt_submit", **asked, request_id=str(uuid4()))


@pytest.mark.parametrize(
    ("pace", "lesson"),
    [(None, "strips"), ("rebuild", "strips"), ("steady", "strips"), ("accelerate", "pizzas")],
)
def test_it_says_how_the_next_lesson_really_starts(pace: Pace | None, lesson: str) -> None:
    child = Child(pace)
    today = child.ask("today_get")
    assert today == {"lesson": lesson, "waiting": False, "again_on": None}
    assert child.start()["question"]["scene"] == lesson
    assert child.ask("today_get") == {**today, "waiting": True}
    child.finish()
    after = child.ask("today_get")
    assert (after["lesson"], after["waiting"]) == ("strips", False)
    assert date.fromisoformat(after["again_on"])


def test_a_lesson_that_was_accepted_comes_first_and_taken_back_it_no_longer_waits() -> None:
    drafts = NoDraft(DRAFT)
    child = Child("accelerate", drafts)
    assert child.ask("today_get") == {"lesson": "accepted", "waiting": False, "again_on": None}
    child.start()
    assert child.ask("today_get")["waiting"]
    drafts.accepted = None
    assert child.ask("today_get") == {"lesson": "pizzas", "waiting": False, "again_on": None}


def test_what_was_written_cannot_be_read_in_it() -> None:
    said = json.dumps([Child(pace).ask("today_get") for pace in (None, "rebuild", "steady", "accelerate")])
    for word in ("rebuild", "steady", "accelerate", "said", "usual", "because", "adult"):
        assert word not in said


def test_it_needs_the_right_to_practise() -> None:
    with pytest.raises(ActionRefused, match="missing_scope"):
        Child(None).ask("today_get", "lesson:read")
