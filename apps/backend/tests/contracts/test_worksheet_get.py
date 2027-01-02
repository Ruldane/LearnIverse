"""`worksheet_get` alone: what an application receives, and what it never receives."""

import asyncio
import json
from typing import Any
from uuid import UUID

import pytest

from learniverse.actions.dispatcher import ActionRefused, Caller, Dispatcher
from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.lessons.adapters.worksheets import WrittenWorksheets
from learniverse.modules.lessons.public import Worksheets
from tests.fakes.actions import Receipts, Trace
from tests.fakes.catalog import fake_catalog
from tests.fakes.oidc import PUBLIC
from tests.fakes.profiles import LEO

CHILD = Actor(UUID(int=8), UUID(int=9), LEO.id)
ADULT = Actor(UUID(int=8))


def ask(asked: dict[str, object], scope: str = "lesson:read", actor: Actor = CHILD) -> dict[str, Any]:
    dispatcher = Dispatcher(fake_catalog(), Trace(), Receipts())
    caller = Caller(actor, frozenset({scope}), "http")
    return asyncio.run(dispatcher.invoke(caller, "worksheet_get", asked)).model_dump()


@pytest.mark.parametrize("language", ["en", "fr"])
def test_gives_what_is_printed_and_the_address_of_the_page(language: Language) -> None:
    given = ask({"locale": language})
    sheet = Worksheets(WrittenWorksheets()).worksheet(language)
    assert set(given) == {"title", "goal", "exercises", "page"}
    assert (given["title"], given["goal"]) == (sheet.title, sheet.goal)
    assert list(given["exercises"]) == [
        {"number": number, "first": one.first, "second": one.second, "statement": one.statement}
        for number, one in enumerate(sheet.exercises, 1)
    ]
    assert given["page"] == f"{PUBLIC}/print?lang={language}&world=mat"


@pytest.mark.parametrize("language", ["en", "fr"])
def test_never_gives_a_solution(language: Language) -> None:
    given = json.dumps(ask({"locale": language}), ensure_ascii=False)
    key = Worksheets(WrittenWorksheets()).answers(language)
    for solution in [*(one.because for one in key.answers), key.activity, key.together, "/answers"]:
        assert solution not in given


@pytest.mark.parametrize(
    ("asked", "scope", "actor", "code"),
    [
        ({}, "lesson:read", CHILD, "invalid_input"),
        ({"locale": "de"}, "lesson:read", CHILD, "invalid_input"),
        ({"locale": "en", "answers": True}, "lesson:read", CHILD, "invalid_input"),
        ({"locale": "en"}, "profile:read", CHILD, "missing_scope"),
        ({"locale": "en"}, "lesson:read", ADULT, "no_active_profile"),
    ],
)
def test_refuses_everything_else(asked: dict[str, object], scope: str, actor: Actor, code: str) -> None:
    with pytest.raises(ActionRefused) as refused:
        ask(asked, scope, actor)
    assert refused.value.code == code
