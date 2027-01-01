"""An order of a job is written down before it is sent, and never sent twice. See ADR 0038."""

from hashlib import sha256
from uuid import UUID

from learniverse.ai.gateway.contracts import (
    Answer,
    Gateway,
    Incomplete,
    Ok,
    Order,
    OrderRefused,
    Outcome,
    Refused,
    Unknown,
    Usage,
)
from learniverse.ai.gateway.prices import most_cost, real_cost
from learniverse.modules.operations.public import Job, ModelCall, ModelCalls, ModelResult

# What a provider adds around an order: its own words, and the marks between ours.
OVERHEAD = 1_000


def most_read(order: Order) -> int:
    """Never under the real figure: a token is one byte at least. About three times too much in French."""
    return len(order.model_dump_json().encode()) + OVERHEAD


def most_tokens(order: Order) -> int:
    return most_read(order) + order.most_output_tokens


class Accounts:
    def __init__(self, gateway: Gateway, calls: ModelCalls) -> None:
        self._gateway, self._calls = gateway, calls

    def step(self, job: Job, name: str) -> Gateway:
        """One order for this name, whatever the number of attempts. A repair is a step with its own name."""
        return _Step(self._gateway, self._calls, job, name)


class _Step:
    def __init__(self, gateway: Gateway, calls: ModelCalls, job: Job, name: str) -> None:
        self._gateway, self._calls, self._job, self._name = gateway, calls, job, name

    async def ask(self, order: Order) -> Answer:
        """Raise `JobRefused` when a ceiling is reached, and `Unavailable` when nothing can be written."""
        digest = sha256(order.model_dump_json(exclude={"request_id"}).encode()).hexdigest()
        most = most_cost(most_read(order), order.most_output_tokens)
        opened = await self._calls.open(
            self._job, ModelCall(self._name, digest, order.purpose, order.prompt, most_tokens(order), most)
        )
        if isinstance(opened, ModelResult):
            return _again(order.request_id, opened)
        try:
            answer = await self._gateway.ask(order.model_copy(update={"request_id": opened}))
        except OrderRefused:
            await self._calls.close(self._job, opened, ModelResult("unavailable", "none", "none"), None)
            raise
        usage = getattr(answer.outcome, "usage", None)
        cost = real_cost(answer.model, usage) if usage else None
        await self._calls.close(self._job, opened, _result(answer), cost)
        return answer.model_copy(update={"request_id": order.request_id})


def _result(answer: Answer) -> ModelResult:
    outcome = answer.outcome
    if isinstance(outcome, Ok | Refused | Incomplete):
        usage, text = outcome.usage, outcome.text if isinstance(outcome, Ok) else None
        return ModelResult(
            outcome.state, answer.provider, answer.model, usage.input_tokens, usage.output_tokens, text
        )
    return ModelResult(outcome.state, answer.provider, answer.model)


def _again(request_id: UUID, kept: ModelResult) -> Answer:
    return Answer(request_id=request_id, provider=kept.provider, model=kept.model, outcome=_outcome(kept))


def _outcome(kept: ModelResult) -> Outcome:
    if kept.input_tokens is None or kept.output_tokens is None:
        return Unknown()
    usage = Usage(input_tokens=kept.input_tokens, output_tokens=kept.output_tokens)
    if kept.outcome == "ok" and kept.answer is not None:
        return Ok(text=kept.answer, usage=usage)
    if kept.outcome == "refused":
        return Refused(usage=usage)
    return Incomplete(usage=usage) if kept.outcome == "incomplete" else Unknown()
