"""After a wrong answer, the child of the session says how they chose. Nothing is judged."""

from dataclasses import replace
from uuid import UUID

from pydantic import Field

from learniverse.actions.catalog import Action, Change
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.assessment.public import Attempts, Explanation
from learniverse.modules.lessons.public import AcceptedLessons, QuestionTexts
from learniverse.modules.tutoring.actions.state import LessonState, describe
from learniverse.modules.tutoring.application.lessons import taught
from learniverse.modules.tutoring.ports import Sessions


class ExplanationSubmitInput(Change):
    """What the child said, in one of four words. Never what somebody thinks about the child."""

    session_id: UUID = Field(description="As given by `lesson_start` or `lesson_get`.")
    turn: int = Field(ge=1, le=20, description="As given with the question that came back.")
    explanation: Explanation = Field(
        description="What the child said, never your own idea. `bigger_number`: they compared the numbers. "
        "`guess`: they guessed. `slip`: they touched the wrong one. `other`: something else."
    )
    locale: Language = Field(description="Language of the question.")


def explanation_submit(
    sessions: Sessions, attempts: Attempts, lessons: AcceptedLessons, texts: QuestionTexts
) -> Action[ExplanationSubmitInput, LessonState]:
    async def handler(actor: Actor, asked: ExplanationSubmitInput) -> LessonState:
        # Held until it is kept: one answer never has two explanations.
        session = await sessions.hold(actor, asked.session_id)
        lesson = await taught(lessons, actor, session) if session else None
        if session is None or lesson is None:
            raise ActionRefused("question_changed")
        answers = await attempts.of(actor, session.id)
        state = describe(session, lesson, answers, texts, asked.locale)
        if state.explanation != "waiting" or asked.turn != state.turn:
            raise ActionRefused("question_changed")
        await attempts.explain(actor, session.id, state.turn - 1, asked.explanation)
        return describe(session, lesson, replace(answers, explanation=asked.explanation), texts, asked.locale)

    return Action(
        name="explanation_submit",
        version=1,
        summary="After a wrong answer, send how the child says they chose. They may say nothing. "
        "Tell the child first: the adults of the family can read it.",
        input_model=ExplanationSubmitInput,
        output_model=LessonState,
        required_scopes=frozenset({"practice:use"}),
        risk="write",
        consent_purposes=frozenset(),
        cost_class="free",
        supports_async=False,
        audit_kind="none",
        agent_callable=True,
        handler=handler,
    )
