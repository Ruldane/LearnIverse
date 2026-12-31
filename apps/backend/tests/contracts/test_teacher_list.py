"""`teacher_list` alone: who can help a child to start, and who was chosen."""

import asyncio
import re
from typing import Any
from uuid import UUID

import pytest

from learniverse.actions.dispatcher import ActionRefused, Caller, Dispatcher
from learniverse.kernel.access import Actor
from tests.fakes.actions import Receipts, Trace
from tests.fakes.catalog import fake_catalog
from tests.fakes.chosen import SameTeacher
from tests.fakes.profiles import LEO

CHILD = Actor(UUID(int=8), UUID(int=9), LEO.id)


def ask(chosen: str | None, asked: dict[str, object], scope: str = "teacher:read") -> list[dict[str, Any]]:
    catalog = fake_catalog(chosen=SameTeacher(chosen))
    caller = Caller(CHILD, frozenset({scope}), "http")
    result = asyncio.run(Dispatcher(catalog, Trace(), Receipts()).invoke(caller, "teacher_list", asked))
    found: list[dict[str, Any]] = result.model_dump()["teachers"]
    return found


def refusal(asked: dict[str, object], scope: str = "teacher:read") -> str:
    with pytest.raises(ActionRefused) as refused:
        ask(None, asked, scope)
    return refused.value.code


@pytest.mark.parametrize("locale", ["en", "fr"])
def test_each_teacher_is_somebody_else_with_all_their_words(locale: str) -> None:
    teachers = ask(None, {"locale": locale})
    assert len(teachers) == 3
    for word in ("id", "name", "about", "opening", "looking"):
        assert len({teacher[word].strip() for teacher in teachers} - {""}) == 3, word


def test_a_teacher_is_the_same_one_in_both_languages() -> None:
    english, french = (ask(None, {"locale": locale}) for locale in ("en", "fr"))
    for one, same in zip(english, french, strict=True):
        assert (one["id"], one["name"]) == (same["id"], same["name"])
        assert one["about"] != same["about"]
        assert one["opening"] != same["opening"]
        assert one["looking"] != same["looking"]


@pytest.mark.parametrize("locale", ["en", "fr"])
def test_a_tip_gives_no_number_and_no_side(locale: str) -> None:
    # It is written next to any question: what fits one of them only would be wrong for the others.
    for teacher in ask(None, {"locale": locale}):
        assert not re.search(r"\d|first|second|premi|deuxi", teacher["looking"].lower()), teacher["id"]


@pytest.mark.parametrize("name", ["bo", "lina", "pico"])
def test_the_chosen_one_is_marked(name: str) -> None:
    assert [t["id"] for t in ask(name, {"locale": "en"}) if t["chosen"]] == [name]


@pytest.mark.parametrize("nobody", [None, "gone"])
def test_without_a_choice_nobody_is_chosen_for_the_child(nobody: str | None) -> None:
    assert not any(teacher["chosen"] for teacher in ask(nobody, {"locale": "en"}))


@pytest.mark.parametrize("wrong", [{}, {"locale": "de"}, {"locale": "en", "profile_id": "1"}], ids=str)
def test_a_caller_chooses_the_language_and_nothing_else(wrong: dict[str, object]) -> None:
    assert refusal(wrong) == "invalid_input"


@pytest.mark.parametrize("scope", ["profile:read", "lesson:read"])
def test_an_older_right_does_not_open_the_teachers(scope: str) -> None:
    assert refusal({"locale": "en"}, scope) == "missing_scope"
