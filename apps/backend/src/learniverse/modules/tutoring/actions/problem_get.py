"""Where the child of the session is in their first problem of maths."""

from pydantic import Field

from learniverse.actions.catalog import Action, Contract
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.kernel.language import Language
from learniverse.modules.lessons.public import ProblemTexts
from learniverse.modules.tutoring.actions.problem_state import ProblemState, describe_problem
from learniverse.modules.tutoring.application.problems import Problems


class ProblemGetInput(Contract):
    """The session says which child. The server chooses the problem."""

    locale: Language = Field(description="Language of the question.")
    again: bool = Field(
        default=False,
        description="`true`: the child wants to do it again. Nothing changes in the middle of a problem.",
    )


def problem_get(problems: Problems, texts: ProblemTexts) -> Action[ProblemGetInput, ProblemState]:
    async def handler(actor: Actor, asked: ProblemGetInput) -> ProblemState:
        try:
            at = await problems.at(actor, again=asked.again)
        except NoActiveProfile:
            raise ActionRefused("no_active_profile") from None
        return describe_problem(at, texts, asked.locale)

    return Action(
        name="problem_get",
        version=1,
        summary="Get the question that waits in the maths problem of the child of this session. "
        "Tell the child first: the adults of the family can read the answers.",
        input_model=ProblemGetInput,
        output_model=ProblemState,
        required_scopes=frozenset({"practice:use"}),
        risk="read",
        consent_purposes=frozenset(),
        cost_class="free",
        supports_async=False,
        audit_kind="none",
        agent_callable=True,
        handler=handler,
    )
