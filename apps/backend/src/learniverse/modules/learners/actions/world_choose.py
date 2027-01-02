"""The child of the session chooses where they work."""

from pydantic import Field

from learniverse.actions.catalog import Action, Change, Contract
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.learners.domain import World
from learniverse.modules.learners.ports import ChosenWorlds


class WorldChooseInput(Change):
    """The place only: the session says which child."""

    world: World = Field(description="Where the same lesson is done. It changes what is drawn.")


class WorldChooseResult(Contract):
    """What this request chose. A later request can have chosen another one."""

    world: World


def world_choose(chosen: ChosenWorlds) -> Action[WorldChooseInput, WorldChooseResult]:
    async def handler(actor: Actor, asked: WorldChooseInput) -> WorldChooseResult:
        try:
            await chosen.choose(actor, asked.world)
        except NoActiveProfile:
            raise ActionRefused("no_active_profile") from None
        return WorldChooseResult(world=asked.world)

    return Action(
        name="world_choose",
        version=1,
        summary="Change where the child of this session works, when the child asks for it.",
        input_model=WorldChooseInput,
        output_model=WorldChooseResult,
        required_scopes=frozenset({"world:write"}),
        risk="write",
        consent_purposes=frozenset(),
        cost_class="free",
        supports_async=False,
        audit_kind="none",
        # Only our page draws a place. An assistant has nothing to show there.
        agent_callable=False,
        handler=handler,
    )
