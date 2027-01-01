"""What the next lesson of the child of the session starts with."""

from datetime import date
from typing import Literal

from pydantic import Field

from learniverse.actions.catalog import Action, Contract
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.tutoring.application.today import Today


class TodayGetInput(Contract):
    """Nothing to send: the session says which child."""


class UsedForMe(Contract):
    """What is used today for this child. Nothing says why."""

    lesson: Literal["strips", "pizzas", "accepted"] = Field(
        description="What the next new lesson starts with. `accepted`: the one that somebody of the family "
        "read and kept for them."
    )
    waiting: bool = Field(description="`true`: a lesson is open. It goes on first, as it began.")
    again_on: date | None = Field(
        description="From this day, doing it again shows what stayed. None before the first finished lesson."
    )


def today_get(today: Today) -> Action[TodayGetInput, UsedForMe]:
    async def handler(actor: Actor, asked: TodayGetInput) -> UsedForMe:
        try:
            mine = await today.mine(actor)
        except NoActiveProfile:
            raise ActionRefused("no_active_profile") from None
        return UsedForMe(lesson=mine.lesson, waiting=mine.waiting, again_on=mine.again_on)

    return Action(
        name="today_get",
        version=1,
        summary="Get what the next lesson of the child of this session starts with.",
        input_model=TodayGetInput,
        output_model=UsedForMe,
        required_scopes=frozenset({"practice:use"}),
        risk="read",
        consent_purposes=frozenset(),
        cost_class="free",
        supports_async=False,
        audit_kind="none",
        agent_callable=True,
        handler=handler,
    )
