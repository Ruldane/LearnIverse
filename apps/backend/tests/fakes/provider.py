"""A provider that says what a test wants, and remembers what it received."""

import asyncio
from collections.abc import Callable
from uuid import UUID

from learniverse.ai.gateway.contracts import Ok, Order, Outcome, Usage

REQUEST = UUID("01a2d000-0000-7000-8000-000000000001")


def order(**over: object) -> Order:
    said = {
        "request_id": REQUEST,
        "purpose": "probe",
        "prompt": "probe/1.0.0",
        "instructions": "Say that you are ready.",
        "material": [],
        "answer_schema": {"type": "object"},
        "most_output_tokens": 50,
    }
    return Order.model_validate({**said, **over})


class FakeProvider:
    name, model = "fake", "fake/1"

    def __init__(self, answer: Callable[[], Outcome] | None = None, seconds: float = 0) -> None:
        self.answer = answer or (
            lambda: Ok(text='{"reply":"ready"}', usage=Usage(input_tokens=7, output_tokens=3))
        )
        self.seconds = seconds
        self.received: list[Order] = []

    async def ask(self, order: Order) -> Outcome:
        self.received.append(order)
        await asyncio.sleep(self.seconds)
        return self.answer()
