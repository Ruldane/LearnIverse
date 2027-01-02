"""The child of the session says that something looks wrong in their lesson."""

from typing import Literal
from uuid import UUID

from pydantic import Field

from learniverse.actions.catalog import Action, Change, Contract
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.assessment.public import Attempts
from learniverse.modules.lessons.public import AcceptedLessons
from learniverse.modules.tutoring.application.lessons import place_after, taught
from learniverse.modules.tutoring.ports import Sessions, Trouble, Troubles, What


class TroubleReportInput(Change):
    """A closed choice only: no word of a child is taken. The server finds the question."""

    session_id: UUID = Field(description="As given by `lesson_start` or `lesson_get`.")
    turn: int = Field(
        ge=1, le=20, description="Number of the answer: the one that is expected, or one before."
    )
    what: What = Field(description="The sentence that the child touched.")


class TroubleReportResult(Contract):
    """Kept for the adults of the family. It does not say that somebody read it."""

    kept: Literal[True]


def trouble_report(
    sessions: Sessions, attempts: Attempts, lessons: AcceptedLessons, troubles: Troubles
) -> Action[TroubleReportInput, TroubleReportResult]:
    async def handler(actor: Actor, asked: TroubleReportInput) -> TroubleReportResult:
        try:
            # Open or ended: the last answer can look wrong too.
            session = await sessions.latest(actor)
        except NoActiveProfile:
            raise ActionRefused("no_active_profile") from None
        if session is None or session.id != asked.session_id:
            raise ActionRefused("question_changed")
        lesson = await taught(lessons, actor, session)
        observed = (await attempts.of(actor, session.id)).observed
        if lesson is None or asked.turn > len(observed) + 1:
            raise ActionRefused("question_changed")
        question = place_after(lesson.parts, observed[: asked.turn - 1]).question
        if question is None:
            raise ActionRefused("question_changed")
        trouble = Trouble(asked.turn, question.first, question.second, asked.what)
        await troubles.keep(actor, session.id, trouble)
        return TroubleReportResult(kept=True)

    return Action(
        name="trouble_report",
        version=1,
        summary="Tell the adults of the family that something looks wrong to the child in this lesson.",
        input_model=TroubleReportInput,
        output_model=TroubleReportResult,
        required_scopes=frozenset({"trouble:report"}),
        risk="write",
        consent_purposes=frozenset(),
        cost_class="free",
        supports_async=False,
        audit_kind="none",
        # It is about what our page shows. An application of somebody else must not speak for the child.
        agent_callable=False,
        handler=handler,
    )
