"""An action and a trace that only exist for the tests of the catalog, the dispatcher and the channels."""

from uuid import UUID

from learniverse.actions.catalog import Action, Contract
from learniverse.kernel.access import Actor


class EchoInput(Contract):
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


async def _echo(_: Actor, asked: EchoInput) -> EchoResult:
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
