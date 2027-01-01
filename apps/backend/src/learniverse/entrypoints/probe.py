"""Asks the gateway one question that holds nothing about anybody: docker compose run --rm probe"""

import asyncio
import os
import sys
from typing import Literal
from uuid import uuid4

from learniverse.adapters.gateway.client import HttpGateway
from learniverse.ai.gateway.asking import Ready, asking
from learniverse.ai.gateway.contracts import Exact, Gateway, Order


class Reply(Exact):
    reply: Literal["ready"]


async def probe(gateway: Gateway) -> tuple[bool, str]:
    """Whether it works, and one line for who runs the application."""
    order = Order(
        request_id=uuid4(),
        purpose="probe",
        prompt="probe/1.0.0",
        instructions='Reply with the word "ready" in the field "reply".',
        material=[],
        answer_schema={},
        most_output_tokens=100,
    )
    told = await asking(gateway, order, Reply)
    if isinstance(told, Ready):
        return True, f"ready: {told.usage.input_tokens} + {told.usage.output_tokens} tokens"
    return False, f"not ready: {told}"


if __name__ == "__main__":
    works, line = asyncio.run(probe(HttpGateway(os.environ["GATEWAY_ORIGIN"])))
    print(line)
    sys.exit(0 if works else 1)
