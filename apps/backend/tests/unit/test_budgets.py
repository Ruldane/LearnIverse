"""What is written before an order is sent, and after its answer."""

import asyncio
from uuid import UUID, uuid4

import pytest
from tests.fakes.provider import REQUEST, order

from learniverse.ai.gateway.budgets import OVERHEAD, Accounts, most_read, most_tokens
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
from learniverse.ai.gateway.prices import most_cost
from learniverse.kernel.access import Actor
from learniverse.modules.operations.public import Job, ModelCall, ModelResult

JOB = Job(uuid4(), Actor(uuid4(), uuid4(), None), "lesson", uuid4(), 1)
CALL = UUID("01a2d000-0000-7000-8000-00000000000a")
USAGE = Usage(input_tokens=7, output_tokens=3)


class FakeCalls:
    def __init__(self, before: ModelResult | None = None) -> None:
        self.before = before
        self.opened: list[tuple[Job, ModelCall]] = []
        self.closed: list[tuple[Job, UUID, ModelResult]] = []
        self.costs: list[int | None] = []

    async def open(self, job: Job, call: ModelCall) -> UUID | ModelResult:
        self.opened.append((job, call))
        return self.before or CALL

    async def close(self, job: Job, call: UUID, result: ModelResult, cost: int | None) -> None:
        self.closed.append((job, call, result))
        self.costs.append(cost)


class FakeGateway:
    def __init__(self, calls: FakeCalls, outcome: Outcome | Exception, model: str = "fake/1") -> None:
        self.calls, self.outcome, self.model = calls, outcome, model
        self.received: list[Order] = []

    async def ask(self, order: Order) -> Answer:
        assert self.calls.opened, "written down before it is sent"
        assert not self.calls.closed
        self.received.append(order)
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return Answer(request_id=order.request_id, provider="fake", model=self.model, outcome=self.outcome)


def ask(
    outcome: Outcome | Exception, before: ModelResult | None = None, asked: Order | None = None
) -> tuple[FakeCalls, FakeGateway, Answer]:
    calls = FakeCalls(before)
    gateway = FakeGateway(calls, outcome)
    answer = asyncio.run(Accounts(gateway, calls).step(JOB, "plan").ask(asked or order()))
    return calls, gateway, answer


def test_an_order_is_written_down_then_sent_then_corrected() -> None:
    calls, gateway, answer = ask(Ok(text="{}", usage=USAGE))
    [(job, call)] = calls.opened
    assert (job, call.step, call.purpose, call.prompt) == (JOB, "plan", "probe", "probe/1.0.0")
    assert (call.most_tokens, call.most_cost) == (most_tokens(order()), most_cost(most_read(order()), 50))
    assert calls.closed == [(JOB, CALL, ModelResult("ok", "fake", "fake/1", 7, 3, "{}"))]
    assert gateway.received == [order(request_id=CALL)], "the two logs name the same call"
    assert answer == Answer(
        request_id=REQUEST, provider="fake", model="fake/1", outcome=Ok(text="{}", usage=USAGE)
    )


@pytest.mark.parametrize(
    ("outcome", "told"),
    [
        (Refused(usage=USAGE), ModelResult("refused", "fake", "fake/1", 7, 3)),
        (Incomplete(usage=USAGE), ModelResult("incomplete", "fake", "fake/1", 7, 3)),
        (Unavailable(reason="busy"), ModelResult("unavailable", "fake", "fake/1")),
        (Unknown(), ModelResult("unknown", "fake", "fake/1")),
    ],
)
def test_every_outcome_is_written(outcome: Outcome, told: ModelResult) -> None:
    calls, _, answer = ask(outcome)
    assert [result for _, _, result in calls.closed] == [told]
    assert answer.outcome == outcome


@pytest.mark.parametrize(
    ("before", "outcome"),
    [
        (ModelResult("ok", "fake", "fake/1", 7, 3, '{"a":1}'), Ok(text='{"a":1}', usage=USAGE)),
        (ModelResult("refused", "fake", "fake/1", 7, 3), Refused(usage=USAGE)),
        (ModelResult("incomplete", "fake", "fake/1", 7, 3), Incomplete(usage=USAGE)),
        (ModelResult("unknown", "none", "none"), Unknown()),
        # Paid and not kept: nobody can say what it was.
        (ModelResult("ok", "fake", "fake/1", 7, 3, None), Unknown()),
    ],
)
def test_what_an_attempt_before_got_is_not_asked_again(before: ModelResult, outcome: Outcome) -> None:
    calls, gateway, answer = ask(Unknown(), before)
    assert (gateway.received, calls.closed) == ([], [])
    assert (answer.request_id, answer.outcome) == (REQUEST, outcome)


@pytest.mark.parametrize(
    ("model", "outcome", "cost"),
    [
        ("claude-opus-5-6", Ok(text="{}", usage=USAGE), 7 * 4 + 3 * 20),
        ("claude-opus-5-6", Refused(usage=USAGE), 7 * 4 + 3 * 20),
        ("claude-opus-5-6", Incomplete(usage=USAGE), 7 * 4 + 3 * 20),
        ("fixture/1", Ok(text="{}", usage=USAGE), 0),
        ("claude-opus-9", Ok(text="{}", usage=USAGE), None),
        ("claude-opus-5-6", Unknown(), None),
        ("claude-opus-5-6", Unavailable(reason="busy"), None),
    ],
)
def test_the_cost_is_the_one_of_the_model_that_answered(
    model: str, outcome: Outcome, cost: int | None
) -> None:
    calls = FakeCalls()
    answer = asyncio.run(Accounts(FakeGateway(calls, outcome, model), calls).step(JOB, "plan").ask(order()))
    assert calls.costs == [cost]
    assert answer.outcome == outcome, "an answer that is paid for is never lost because of a count"


def test_an_order_that_the_gateway_refuses_costs_nothing() -> None:
    calls = FakeCalls()
    accounts = Accounts(FakeGateway(calls, OrderRefused("too_long")), calls)
    with pytest.raises(OrderRefused):
        asyncio.run(accounts.step(JOB, "plan").ask(order()))
    assert [result for _, _, result in calls.closed] == [ModelResult("unavailable", "none", "none")]


def test_a_defect_while_it_is_sent_leaves_unknown_behind() -> None:
    calls = FakeCalls()
    with pytest.raises(ZeroDivisionError):
        asyncio.run(Accounts(FakeGateway(calls, ZeroDivisionError()), calls).step(JOB, "plan").ask(order()))
    assert calls.closed == [], "it was born unknown"


def test_the_same_words_have_the_same_digest_and_no_other() -> None:
    def digest(asked: Order) -> str:
        return ask(Unknown(), asked=asked)[0].opened[0][1].digest

    assert digest(order()) == digest(order(request_id=uuid4()))
    others = (
        order(instructions="Say that you are not ready."),
        order(material=[{"handle": "ev_1", "text": "a"}]),
        order(answer_schema={}),
        order(prompt="probe/1.0.1"),
        order(most_output_tokens=51),
    )
    digests = {digest(asked) for asked in (order(), *others)}
    assert len(digests) == 6
    assert all(len(one) == 64 for one in digests)


def test_the_most_is_never_under_what_is_sent() -> None:
    """A token is one byte at least: a child who writes in Arabic is not counted for less."""
    plain = most_tokens(order(material=[{"handle": "ev_1", "text": "a" * 100}]))
    assert most_tokens(order(material=[{"handle": "ev_1", "text": "ع" * 100}])) >= plain + 100
    assert plain >= 100 + len("Say that you are ready.") + OVERHEAD + 50
    assert most_tokens(order(most_output_tokens=60)) == most_tokens(order(most_output_tokens=50)) + 10
