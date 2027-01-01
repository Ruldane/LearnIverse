"""The line that who runs the application reads."""

import asyncio

from tests.fakes.provider import FakeProvider

from learniverse.ai.gateway.contracts import Ok, Outcome, Unavailable, Usage
from learniverse.ai.gateway.doorkeeper import PURPOSES, Doorkeeper
from learniverse.entrypoints.probe import probe


def line(outcome: Outcome) -> tuple[bool, str]:
    return asyncio.run(probe(Doorkeeper(FakeProvider(lambda: outcome), PURPOSES)))


def test_it_says_which_model_answered_and_what_it_took() -> None:
    told = Ok(text='{"reply":"ready"}', usage=Usage(input_tokens=7, output_tokens=3))
    assert line(told) == (True, "fake/1, ready: 7 + 3 tokens")


def test_it_says_why_it_is_not_ready() -> None:
    works, said = line(Unavailable(reason="not_allowed"))
    assert not works
    assert "not_allowed" in said
