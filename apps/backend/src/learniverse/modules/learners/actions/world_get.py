"""Where the child of the session chose to work."""

from pydantic import Field

from learniverse.actions.catalog import Action, Contract
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.learners.domain import World, known_world
from learniverse.modules.learners.ports import ChosenWorlds


class WorldGetInput(Contract):
    """Nothing to say: the session says which child."""


class WorldGetResult(Contract):
    """The place where the lesson opens."""

    world: World | None = Field(description="None before a choice.")


def world_get(chosen: ChosenWorlds) -> Action[WorldGetInput, WorldGetResult]:
    async def handler(actor: Actor, asked: WorldGetInput) -> WorldGetResult:
        try:
            return WorldGetResult(world=known_world(await chosen.of(actor)))
        except NoActiveProfile:
            raise ActionRefused("no_active_profile") from None

    return Action(
        name="world_get",
        version=1,
        summary="Say where the child of this session chose to work.",
        input_model=WorldGetInput,
        output_model=WorldGetResult,
        required_scopes=frozenset({"world:read"}),
        risk="read",
        consent_purposes=frozenset(),
        cost_class="free",
        supports_async=False,
        audit_kind="none",
        # Only our page draws a place. An assistant has nothing to show there.
        agent_callable=False,
        handler=handler,
    )
