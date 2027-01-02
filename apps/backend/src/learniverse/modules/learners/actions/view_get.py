"""How the child of the session chose to see a lesson."""

from pydantic import Field

from learniverse.actions.catalog import Action, Contract
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.learners.domain import Letters
from learniverse.modules.learners.ports import ChosenViews


class ViewGetInput(Contract):
    """Nothing to say: the session says which child."""


class ViewGetResult(Contract):
    """As usual before a choice."""

    letters: Letters = Field(description="The size of everything that is written.")
    one_at_a_time: bool = Field(description="A question is read first, then answered.")


def view_get(chosen: ChosenViews) -> Action[ViewGetInput, ViewGetResult]:
    async def handler(actor: Actor, asked: ViewGetInput) -> ViewGetResult:
        try:
            view = await chosen.of(actor)
        except NoActiveProfile:
            raise ActionRefused("no_active_profile") from None
        return ViewGetResult(letters=view.letters, one_at_a_time=view.one_at_a_time)

    return Action(
        name="view_get",
        version=1,
        summary="Say how the child of this session chose to see a lesson.",
        input_model=ViewGetInput,
        output_model=ViewGetResult,
        required_scopes=frozenset({"view:read"}),
        risk="read",
        consent_purposes=frozenset(),
        cost_class="free",
        supports_async=False,
        audit_kind="none",
        # It could say how a child sees or reads. Only the page that obeys it needs it.
        agent_callable=False,
        handler=handler,
    )
