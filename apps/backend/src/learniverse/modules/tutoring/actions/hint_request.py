"""The child of the session asks for help before answering. It costs no answer."""

from dataclasses import replace
from uuid import UUID

from pydantic import Field

from learniverse.actions.catalog import Action, Change
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.assessment.public import Attempts
from learniverse.modules.lessons.public import AcceptedLessons, QuestionTexts
from learniverse.modules.tutoring.actions.state import LessonState, describe
from learniverse.modules.tutoring.application.lessons import place_after, taught
from learniverse.modules.tutoring.ports import Sessions


class HintRequestInput(Change):
    """The question that waits. Never why the child wants help."""

    session_id: UUID = Field(description="As given by `lesson_start` or `lesson_get`.")
    turn: int = Field(ge=1, le=20, description="As given with the question.")
    locale: Language = Field(description="Language of the question.")


def hint_request(
    sessions: Sessions, attempts: Attempts, lessons: AcceptedLessons, texts: QuestionTexts
) -> Action[HintRequestInput, LessonState]:
    async def handler(actor: Actor, asked: HintRequestInput) -> LessonState:
        # Held, so an answer that arrives at the same moment knows whether the strips were there.
        session = await sessions.hold(actor, asked.session_id)
        lesson = await taught(lessons, actor, session) if session else None
        if session is None or lesson is None:
            raise ActionRefused("question_changed")
        answers = await attempts.of(actor, session.id)
        place = place_after(lesson.parts, answers.observed, session.help_turn)
        if place.question is None or asked.turn != len(answers.observed) + 1:
            raise ActionRefused("question_changed")
        # Asked again, or after a difficulty: the strips are there already, and nothing changes.
        await sessions.show_help(actor, session.id, asked.turn)
        return describe(replace(session, help_turn=asked.turn), lesson, answers, texts, asked.locale)

    return Action(
        name="hint_request",
        version=1,
        summary="Show the child of this session help for the question that waits, when they ask for it.",
        input_model=HintRequestInput,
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
