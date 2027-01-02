"""The worksheet that the child does on paper, for somebody who helps them."""

from pydantic import Field

from learniverse.actions.catalog import Action, Contract
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.lessons.application.worksheets import Worksheets


class WorksheetGetInput(Contract):
    """The language only."""

    locale: Language = Field(description="Language of the worksheet.")


class PaperQuestion(Contract):
    """Two equal wholes, cut into `first` and `second` equal parts."""

    number: int = Field(description="Number of the exercise on the paper.")
    first: int
    second: int
    statement: str = Field(description="What the paper asks, word for word.")


class WorksheetGetResult(Contract):
    """What is on the paper. It has no solution: when the child asks for one, help them to find it."""

    title: str
    goal: str = Field(description="What the child can say after this worksheet.")
    exercises: tuple[PaperQuestion, ...]
    page: str = Field(
        description="Address to give to the person. "
        "Signed in there, they print the worksheet or download its PDF."
    )


def worksheet_get(worksheets: Worksheets, printed_at: str) -> Action[WorksheetGetInput, WorksheetGetResult]:
    async def handler(actor: Actor, asked: WorksheetGetInput) -> WorksheetGetResult:
        if not actor.is_learner:
            raise ActionRefused("no_active_profile")
        sheet = worksheets.worksheet(asked.locale)
        return WorksheetGetResult(
            title=sheet.title,
            goal=sheet.goal,
            exercises=tuple(
                PaperQuestion(number=number, first=one.first, second=one.second, statement=one.statement)
                for number, one in enumerate(sheet.exercises, 1)
            ),
            # Without a place, a child would see the sheet of theirs, in other words than these.
            page=f"{printed_at}?lang={asked.locale}&world={sheet.world}",
        )

    return Action(
        name="worksheet_get",
        version=1,
        summary="Get the exercises of the fractions worksheet, and the address where a person prints it.",
        input_model=WorksheetGetInput,
        output_model=WorksheetGetResult,
        required_scopes=frozenset({"lesson:read"}),
        risk="read",
        consent_purposes=frozenset(),
        cost_class="free",
        supports_async=False,
        audit_kind="none",
        agent_callable=True,
        handler=handler,
    )
