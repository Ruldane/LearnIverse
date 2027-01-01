"""Asks the writer for cases of its prompt, by hand, and prints what a person has to judge.

See docs/ai/prompts/writer.md. No receipt and no ceiling: each name is at most two orders, so name few.
"""

import asyncio
import json
import os
import sys
from collections.abc import Sequence
from dataclasses import asdict

from learniverse.adapters.gateway.client import HttpGateway
from learniverse.ai.context.compiler import Passage
from learniverse.ai.context.wanted import Wanted
from learniverse.ai.gateway.contracts import Answer, Gateway, Order
from learniverse.ai.gateway.prices import real_cost
from learniverse.ai.prompts.loading import PROMPTS
from learniverse.ai.writer.repairs import AGAIN
from learniverse.ai.writer.writing import Drafted, Writer
from learniverse.bootstrap.secret_files import secret

CASES = {one.stem: one for one in sorted((PROMPTS / "writer" / "v1" / "cases").glob("*.json"))}


class Counting:
    """What one case took, and what its second order had to say about the first draft."""

    def __init__(self, to: Gateway) -> None:
        self._to = to
        self.read = self.written = self.cost = 0
        self.refused = ""

    async def ask(self, order: Order) -> Answer:
        self.refused = order.instructions.partition(AGAIN)[2].strip()
        answer = await self._to.ask(order)
        if usage := getattr(answer.outcome, "usage", None):
            self.read += usage.input_tokens
            self.written += usage.output_tokens
            self.cost += real_cost(answer.model, usage) or 0
        return answer


async def rehearse(gateway: Gateway, names: Sequence[str]) -> list[str]:
    if not names or not set(names) <= set(CASES):
        raise SystemExit(f"Give one case or more: {', '.join(CASES)}. Each one can be paid.")
    said = []
    for name in names:
        said += await _case(gateway, name)
    return said


async def _case(gateway: Gateway, name: str) -> list[str]:
    case = json.loads(CASES[name].read_text("utf-8"))
    counting = Counting(gateway)
    passages = [Passage(**one) for one in case["passages"]]
    told = await Writer().write(lambda _: counting, Wanted(**case["want"]), passages)
    end = "drafted" if isinstance(told, Drafted) else told.why
    said = [f"\n## {name}", f"Look for: {case['a_person_looks_for']}"]
    said.append(f"{end}, {'as' if end == case['ends'] else 'and'} the case says {case['ends']}")
    if counting.refused:
        said.append(f"The first draft was refused:\n{counting.refused}")
    if isinstance(told, Drafted):
        said.append(json.dumps(asdict(told.lesson), ensure_ascii=False, indent=1))
    # A model without a price is free here, as the invented one. The bill is at the provider.
    said.append(f"{counting.read} + {counting.written} tokens, {counting.cost / 10_000:.2f} cents")
    return said


if __name__ == "__main__":
    gateway = HttpGateway(os.environ["GATEWAY_ORIGIN"], secret(os.environ, "GATEWAY_TOKEN_FILE"))
    print("\n".join(asyncio.run(rehearse(gateway, sys.argv[1:]))))
