"""The rules before a call to a provider, and the name of everything that can happen."""

import asyncio
import json
import logging
from uuid import uuid4

import pytest
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from tests.fakes.provider import REQUEST, FakeProvider, order

from learniverse.ai.gateway.asking import Misshapen, Ready, asking
from learniverse.ai.gateway.contracts import (
    Answer,
    Incomplete,
    Ok,
    Order,
    OrderRefused,
    Outcome,
    Refused,
    Unavailable,
    Unknown,
    Usage,
)
from learniverse.ai.gateway.doorkeeper import PURPOSES, Doorkeeper, Purpose

USAGE = Usage(input_tokens=7, output_tokens=3)
PROBE = PURPOSES["probe"]


def ask(provider: FakeProvider, asked: Order | None = None, purpose: Purpose = PROBE) -> Answer:
    return asyncio.run(Doorkeeper(provider, {"probe": purpose}).ask(asked or order()))


def material(text: str = "Un gâteau.", handle: str = "ev_1") -> dict[str, str]:
    return {"handle": handle, "text": text}


def test_an_order_reaches_the_provider_as_it_is_and_the_answer_says_who_gave_it() -> None:
    provider, asked = FakeProvider(), order(material=[material()])
    answer = ask(provider, asked)
    assert provider.received == [asked]
    assert answer == Answer(
        request_id=REQUEST, provider="fake", model="fake/1", outcome=Ok(text='{"reply":"ready"}', usage=USAGE)
    )


def test_an_order_for_one_recipient_goes_to_no_other() -> None:
    """A family said yes to one name. The settings can change after."""
    provider = FakeProvider()
    with pytest.raises(OrderRefused) as refusal:
        ask(provider, order(only_for="anthropic"))
    assert (refusal.value.code, provider.received) == ("another_recipient", [])
    assert ask(provider, order(only_for="fake")).outcome.state == "ok"


@pytest.mark.parametrize(
    "extra",
    [
        {"provider": "openai"},
        {"model": "big"},
        {"url": "http://elsewhere"},
        {"tools": []},
        {"child": "Léo"},
        {"material": [{"handle": "ev_1", "text": "a", "file_name": "leo.pdf"}]},
    ],
)
def test_an_order_has_no_place_for_anything_else(extra: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        order(**extra)


@pytest.mark.parametrize(
    "wrong",
    [
        {"purpose": "Write a lesson"},
        {"prompt": "probe"},
        {"prompt": "probe/latest"},
        {"instructions": ""},
        {"most_output_tokens": 0},
        {"most_output_tokens": "50"},
        {"material": [material(handle="Léo")]},
        {"material": [material(text="")]},
        {"request_id": "1"},
        {"material": [material(handle=f"ev_{number}") for number in range(41)]},
    ],
)
def test_what_is_badly_written_is_not_an_order(wrong: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        order(**wrong)


@pytest.mark.parametrize(
    ("asked", "code"),
    [
        (order(purpose="lesson"), "unknown_purpose"),
        (order(most_output_tokens=PROBE.most_output_tokens + 1), "too_many_tokens"),
        (order(instructions="a" * PROBE.most_letters), "too_long"),
        (order(material=[material("a" * PROBE.most_letters)]), "too_long"),
        (order(answer_schema={"description": "a" * PROBE.most_letters}), "too_long"),
        (order(material=[material("one"), material("two")]), "same_handle"),
    ],
)
def test_what_its_purpose_does_not_allow_reaches_nobody(asked: Order, code: str) -> None:
    provider = FakeProvider()
    with pytest.raises(OrderRefused) as refused:
        ask(provider, asked)
    assert (refused.value.code, provider.received) == (code, [])


def test_an_order_can_be_as_large_as_its_purpose_allows() -> None:
    schema = len(json.dumps({"type": "object"}))
    asked = order(
        instructions="a" * (PROBE.most_letters - schema - 3),
        material=[material("abc")],
        most_output_tokens=PROBE.most_output_tokens,
    )
    assert ask(FakeProvider(), asked).outcome.state == "ok"


@pytest.mark.parametrize(
    "outcome",
    [Refused(usage=USAGE), Incomplete(usage=USAGE), Unavailable(reason="too_many"), Unknown()],
)
def test_what_a_provider_says_is_told_as_it_is(outcome: Outcome) -> None:
    provider = FakeProvider(lambda: outcome)
    assert ask(provider).outcome == outcome
    assert len(provider.received) == 1, "nothing is tried twice"


def test_what_a_provider_cannot_write_is_a_defect_of_who_asks() -> None:
    def no() -> Outcome:
        raise OrderRefused("shape_not_supported")

    with pytest.raises(OrderRefused, match="shape_not_supported"):
        ask(FakeProvider(no))


def breaks() -> Outcome:
    raise RuntimeError("Un gâteau pour Léo")


def test_a_provider_that_breaks_may_have_been_paid(caplog: pytest.LogCaptureFixture) -> None:
    provider = FakeProvider(breaks)
    assert ask(provider).outcome == Unknown()
    assert len(provider.received) == 1
    assert "RuntimeError" in caplog.text
    assert "gâteau" not in caplog.text


def test_a_provider_that_is_too_slow_may_have_been_paid() -> None:
    slow = Purpose(most_letters=1000, most_output_tokens=50, seconds=0.01)
    assert ask(FakeProvider(seconds=5), purpose=slow).outcome == Unknown()


def test_a_stop_is_not_an_answer() -> None:
    """Who stops the process must be obeyed."""

    async def stopped() -> None:
        keeper = Doorkeeper(FakeProvider(seconds=5), PURPOSES)
        task = asyncio.create_task(keeper.ask(order()))
        await asyncio.sleep(0.01)
        task.cancel()
        await task

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(stopped())


def test_the_log_has_sizes_and_codes_and_no_word(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    secret = FakeProvider(lambda: Ok(text='{"reply":"Bravo Léo"}', usage=USAGE))
    ask(secret, order(instructions="Parle à Léo.", material=[material("Le cahier de Léo.")]))
    [line] = caplog.messages
    assert "Léo" not in line
    for part in ("probe", "probe/1.0.0", "fake/1", "ok", "7", "3", str(REQUEST)):
        assert part in line


class Reply(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    reply: str = Field(max_length=10)


class Said:
    """A gateway that gives this outcome, and keeps the order."""

    def __init__(self, outcome: Outcome) -> None:
        self.outcome = outcome
        self.orders: list[Order] = []

    async def ask(self, order: Order) -> Answer:
        self.orders.append(order)
        return Answer(request_id=order.request_id, provider="fake", model="fake/1", outcome=self.outcome)


def ready(outcome: Outcome) -> object:
    gateway = Said(outcome)
    told = asyncio.run(asking(gateway, order(), Reply))
    assert [asked.answer_schema for asked in gateway.orders] == [Reply.model_json_schema()]
    return told


def test_an_answer_of_the_right_shape_is_ready_to_use() -> None:
    told = ready(Ok(text='{"reply":"ready"}', usage=USAGE))
    assert told == Ready(Reply(reply="ready"), USAGE, "fake/1")


@pytest.mark.parametrize(
    ("text", "wrong"),
    [
        ('{"reply":"Bravo Léo, bravo"}', ["reply: string_too_long"]),
        ('{"reply":3,"Léo":1}', ["reply: string_type", "?: extra_forbidden"]),
        ("Léo", [": json_invalid"]),
        ("", [": json_invalid"]),
    ],
)
def test_an_answer_of_another_shape_says_where_and_never_the_words(text: str, wrong: list[str]) -> None:
    assert ready(Ok(text=text, usage=USAGE)) == Misshapen(wrong, USAGE)


@pytest.mark.parametrize(
    "outcome", [Refused(usage=USAGE), Incomplete(usage=USAGE), Unavailable(reason="busy"), Unknown()]
)
def test_the_other_outcomes_are_given_as_they_are(outcome: Outcome) -> None:
    assert ready(outcome) == outcome


def test_an_answer_to_something_else_is_not_used() -> None:
    class Mixed(Said):
        async def ask(self, order: Order) -> Answer:
            return (await super().ask(order)).model_copy(update={"request_id": uuid4()})

    assert asyncio.run(asking(Mixed(Ok(text='{"reply":"ready"}', usage=USAGE)), order(), Reply)) == Unknown()
