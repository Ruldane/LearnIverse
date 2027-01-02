"""The child of the session chooses how they see a lesson, and how they hear it."""

from pydantic import Field

from learniverse.actions.catalog import Action, Change, Contract
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.learners.domain import Letters, Speed, ViewWish
from learniverse.modules.learners.ports import ChosenViews


class ViewChooseInput(Change):
    """All the choices together: the session says which child."""

    letters: Letters = Field(description="The size of everything that is written.")
    one_at_a_time: bool = Field(description="A question is read first, then answered.")
    speed: Speed | None = Field(
        default=None, description="How fast a lesson is read aloud. Without it, it stays as it was."
    )


class ViewChooseResult(Contract):
    """What this request chose. A later request can have chosen another one."""

    letters: Letters
    one_at_a_time: bool
    speed: Speed | None


def view_choose(chosen: ChosenViews) -> Action[ViewChooseInput, ViewChooseResult]:
    async def handler(actor: Actor, asked: ViewChooseInput) -> ViewChooseResult:
        try:
            await chosen.choose(actor, ViewWish(asked.letters, asked.one_at_a_time, asked.speed))
        except NoActiveProfile:
            raise ActionRefused("no_active_profile") from None
        return ViewChooseResult(letters=asked.letters, one_at_a_time=asked.one_at_a_time, speed=asked.speed)

    return Action(
        name="view_choose",
        version=1,
        summary="Change how the child of this session sees or hears a lesson, when the child asks for it.",
        input_model=ViewChooseInput,
        output_model=ViewChooseResult,
        required_scopes=frozenset({"view:write"}),
        risk="write",
        consent_purposes=frozenset(),
        cost_class="free",
        supports_async=False,
        audit_kind="none",
        # It could say how a child sees, reads or understands. Only the page that obeys it needs it.
        agent_callable=False,
        handler=handler,
    )
