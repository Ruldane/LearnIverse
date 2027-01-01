"""One order for the gateway, inside a budget. Rights are checked before. See ADR 0044."""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from learniverse.ai.context.wanted import Prompt, Wanted, asked
from learniverse.ai.gateway.budgets import most_tokens
from learniverse.ai.gateway.contracts import Material, Order

# An order and its answer. Counted in bytes, so the real tokens are always under.
MOST_TOKENS = 14_000
MOST_EVIDENCE, MOST_PASSAGES = 3_800, 8

type Reason = Literal["twice", "no_room"]


class NoEvidence(Exception):
    """Nothing to work on. Without it, a model would write from what it remembers."""


@dataclass(frozen=True)
class Passage:
    """`source` finds it again on our side, and is never sent. `handle`: how its name for the model begins."""

    source: str
    text: str
    handle: str = "ev"


@dataclass(frozen=True)
class Trace:
    """What was sent, without a word of it."""

    bytes: dict[str, int]
    most_tokens: int
    handles: dict[str, str]
    left_out: dict[str, Reason]


@dataclass(frozen=True)
class Compiled:
    order: Order
    trace: Trace


def compiled(
    prompt: Prompt,
    want: Wanted,
    passages: Sequence[Passage],
    kind: type[BaseModel],
    request_id: UUID,
    again: Sequence[str] = (),
    only_for: str | None = None,
) -> Compiled:
    """The most useful passages come first. `again` is what a repair adds, in our words.
    `only_for` is the one provider that may receive these passages.

    Raise `NoEvidence`, and `ValueError` for a defect of ours."""
    order = Order(
        request_id=request_id,
        purpose=prompt.purpose,
        prompt=prompt.name,
        # What never changes comes first: a provider can then keep it.
        instructions="\n".join([prompt.instructions, asked(want), *again]),
        material=[],
        answer_schema=kind.model_json_schema(),
        most_output_tokens=prompt.most_output_tokens,
        only_for=only_for,
    )
    if most_tokens(order) > MOST_TOKENS:
        raise ValueError(f"{prompt.name} does not fit in {MOST_TOKENS} without any evidence")
    handles: dict[str, str] = {}
    left_out: dict[str, Reason] = {}
    seen: set[str] = set()
    for passage in passages:
        same = " ".join(passage.text.casefold().split())
        if not same:
            continue
        if same in seen:
            left_out[passage.source] = "twice"
            continue
        seen.add(same)
        number = sum(one.startswith(f"{passage.handle}_") for one in handles) + 1
        handle = f"{passage.handle}_{number}"
        longer = order.model_copy(
            update={"material": [*order.material, Material(handle=handle, text=passage.text)]}
        )
        if _fits(longer):
            order, handles[handle] = longer, passage.source
        else:
            left_out[passage.source] = "no_room"
    if not handles:
        raise NoEvidence
    return Compiled(order, Trace(_sizes(order), most_tokens(order), handles, left_out))


def _fits(order: Order) -> bool:
    return (
        len(order.material) <= MOST_PASSAGES
        and _sizes(order)["evidence"] <= MOST_EVIDENCE
        and most_tokens(order) <= MOST_TOKENS
    )


def _sizes(order: Order) -> dict[str, int]:
    return {
        "instructions": len(order.instructions.encode()),
        "shape": len(json.dumps(order.answer_schema).encode()),
        "evidence": sum(len(one.text.encode()) for one in order.material),
    }
