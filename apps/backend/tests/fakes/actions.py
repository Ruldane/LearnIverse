"""Actions, a trace and receipts for the tests of the catalog, the dispatcher and the channels."""

from collections.abc import Awaitable, Callable
from dataclasses import replace
from typing import Any
from uuid import UUID

from learniverse.actions.catalog import Action, Change, Contract
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import RequestReused


class EchoInput(Contract):
    lesson: UUID
    minutes: int = 5


class ChangeInput(Change):
    lesson: UUID
    minutes: int = 5


class EchoResult(Contract):
    lesson: UUID
    minutes: int


class Trace:
    """Keeps what the dispatcher says about a refusal. `broken` raises instead."""

    def __init__(self, broken: Exception | None = None) -> None:
        self.kept: list[tuple[Actor | None, str, str | None, str]] = []
        self._broken = broken

    async def record(self, actor: Actor | None, channel: str, action: str | None, code: str) -> None:
        if self._broken:
            raise self._broken
        self.kept.append((actor, channel, action, code))


class Receipts:
    """Kept in memory, without any of the guarantees of the real ones."""

    def __init__(self) -> None:
        self.kept: dict[tuple[Actor, str, UUID], tuple[str, str]] = {}

    async def once(
        self, actor: Actor, action: str, request_id: UUID, asked: str, act: Callable[[], Awaitable[str]]
    ) -> str:
        key = (actor, action, request_id)
        if key not in self.kept:
            self.kept[key] = (asked, await act())
        before, answer = self.kept[key]
        if before != asked:
            raise RequestReused
        return answer


async def _echo(_: Actor, asked: EchoInput | ChangeInput) -> EchoResult:
    return EchoResult(lesson=asked.lesson, minutes=asked.minutes)


ECHO = Action(
    name="echo",
    version=1,
    summary="Repeat what was asked.",
    input_model=EchoInput,
    output_model=EchoResult,
    required_scopes=frozenset({"profile:read"}),
    risk="read",
    consent_purposes=frozenset(),
    cost_class="free",
    supports_async=False,
    audit_kind="none",
    agent_callable=False,
    handler=_echo,
)
_WRITES: dict[str, Any] = {"name": "change", "input_model": ChangeInput, "risk": "write"}
CHANGE = replace(ECHO, **_WRITES)
