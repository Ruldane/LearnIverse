"""An action that only exists for the tests of the catalog and the dispatcher."""

from uuid import UUID

from learniverse.actions.catalog import Action, Contract
from learniverse.kernel.access import Actor


class EchoInput(Contract):
    lesson: UUID
    minutes: int = 5


class EchoResult(Contract):
    lesson: UUID
    minutes: int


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
