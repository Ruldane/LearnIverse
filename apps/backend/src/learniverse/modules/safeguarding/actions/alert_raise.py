"""The child of the session says that something is wrong in their life."""

from typing import Literal

from pydantic import Field

from learniverse.actions.catalog import Action, Change, Contract
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.safeguarding.domain import Reason
from learniverse.modules.safeguarding.ports import Alerts


class AlertRaiseInput(Change):
    """A closed choice only: the session says which child, and no word of a child is taken."""

    reason: Reason = Field(description="The sentence that the child touched.")


class AlertRaiseResult(Contract):
    """Kept for the owner of the application. It does not say that somebody read it."""

    kept: Literal[True]


def alert_raise(alerts: Alerts) -> Action[AlertRaiseInput, AlertRaiseResult]:
    async def handler(actor: Actor, asked: AlertRaiseInput) -> AlertRaiseResult:
        try:
            await alerts.keep(actor, asked.reason)
        except NoActiveProfile:
            raise ActionRefused("no_active_profile") from None
        return AlertRaiseResult(kept=True)

    return Action(
        name="alert_raise",
        version=1,
        summary="Tell the owner of the application that the child of this session asks for help.",
        input_model=AlertRaiseInput,
        output_model=AlertRaiseResult,
        required_scopes=frozenset({"alert:raise"}),
        risk="write",
        consent_purposes=frozenset(),
        cost_class="free",
        supports_async=False,
        audit_kind="none",
        # The child touches it on our page. An application of somebody else must not speak for them.
        agent_callable=False,
        handler=handler,
    )
