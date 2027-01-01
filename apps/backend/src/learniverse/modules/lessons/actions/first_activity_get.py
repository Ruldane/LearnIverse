"""The first problem of the child who is learning."""

from pydantic import Field

from learniverse.actions.catalog import Action, Contract
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.kernel.language import Language
from learniverse.modules.learners.public import StartingPaces
from learniverse.modules.lessons.application.worksheets import first_in_maths
from learniverse.modules.lessons.ports import Statements


class FirstActivityGetInput(Contract):
    """The language only: the session says which child."""

    locale: Language = Field(description="Language of the problem.")


class FirstActivityGetResult(Contract):
    """A problem to solve on paper."""

    # Never the name of the activity, the reason of the choice or the solution: a child can read this result.
    statement: str = Field(description="What to give to the child, word for word.")


def first_activity_get(
    paces: StartingPaces, statements: Statements
) -> Action[FirstActivityGetInput, FirstActivityGetResult]:
    async def handler(actor: Actor, asked: FirstActivityGetInput) -> FirstActivityGetResult:
        try:
            pace = await paces.of(actor, "mathematics")
        except NoActiveProfile:
            raise ActionRefused("no_active_profile") from None
        return FirstActivityGetResult(statement=statements.of(first_in_maths(pace), asked.locale))

    return Action(
        name="first_activity_get",
        version=1,
        summary="Get the first maths problem of the child who is learning in this session.",
        input_model=FirstActivityGetInput,
        output_model=FirstActivityGetResult,
        required_scopes=frozenset({"lesson:read"}),
        risk="read",
        consent_purposes=frozenset(),
        cost_class="free",
        supports_async=False,
        audit_kind="none",
        agent_callable=True,
        handler=handler,
    )
