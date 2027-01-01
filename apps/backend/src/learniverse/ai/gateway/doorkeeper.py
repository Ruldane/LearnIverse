"""The rules before a call to a provider. It asks once, and never asks another provider instead."""

import asyncio
import json
import logging
from collections.abc import Mapping
from dataclasses import dataclass

from learniverse.ai.gateway.contracts import Answer, Order, OrderRefused, Outcome, Provider, Unknown

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Purpose:
    """What one kind of order may take. `most_letters` counts all that is sent."""

    most_letters: int
    most_output_tokens: int
    seconds: float


# `probe` is for who runs the application. What a model thinks counts as written, so it needs room.
PURPOSES: Mapping[str, Purpose] = {
    "probe": Purpose(most_letters=2_000, most_output_tokens=1_000, seconds=60),
    "lesson": Purpose(most_letters=10_000, most_output_tokens=3_000, seconds=120),
}


class Doorkeeper:
    def __init__(self, provider: Provider, purposes: Mapping[str, Purpose]) -> None:
        self._provider, self._purposes = provider, purposes

    async def ask(self, order: Order) -> Answer:
        outcome = await self._send(order, self._allowed(order))
        usage = getattr(outcome, "usage", None)
        tokens = f"{usage.input_tokens} + {usage.output_tokens}" if usage else "no"
        said = f"{order.purpose}, {order.prompt}, {self._provider.model}: {outcome.state}, {tokens} tokens"
        log.info("%s, request %s", said, order.request_id)
        return Answer(
            request_id=order.request_id,
            provider=self._provider.name,
            model=self._provider.model,
            outcome=outcome,
        )

    def _allowed(self, order: Order) -> Purpose:
        if order.only_for not in (None, self._provider.name):
            raise OrderRefused("another_recipient")
        purpose = self._purposes.get(order.purpose)
        if purpose is None:
            raise OrderRefused("unknown_purpose")
        if order.most_output_tokens > purpose.most_output_tokens:
            raise OrderRefused("too_many_tokens")
        sent = [order.instructions, json.dumps(order.answer_schema), *(one.text for one in order.material)]
        if sum(map(len, sent)) > purpose.most_letters:
            raise OrderRefused("too_long")
        if len({one.handle for one in order.material}) != len(order.material):
            raise OrderRefused("same_handle")
        return purpose

    async def _send(self, order: Order, purpose: Purpose) -> Outcome:
        try:
            async with asyncio.timeout(purpose.seconds):
                return await self._provider.ask(order)
        except OrderRefused:
            raise
        except Exception as error:
            # Only the kind of error: its text could hold words of the order.
            log.warning("%s: %s", self._provider.model, type(error).__name__)
            return Unknown()
