"""Where the child of the session is in their lesson."""

from pydantic import Field

from learniverse.actions.catalog import Action, Contract
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.kernel.language import Language
from learniverse.modules.assessment.public import Attempts
from learniverse.modules.lessons.public import AcceptedLessons, QuestionTexts
from learniverse.modules.tutoring.actions.state import LessonState, describe
from learniverse.modules.tutoring.application.lessons import SkillMemory, taught
from learniverse.modules.tutoring.ports import Sessions


class LessonGetInput(Contract):
    """The language only: the session says which child."""

    locale: Language = Field(description="Language of the question.")


class LessonGetResult(Contract):
    """The lesson that is open, or the last one that ended."""

    session: LessonState | None = Field(description="None before the first lesson.")


def lesson_get(
    sessions: Sessions,
    attempts: Attempts,
    lessons: AcceptedLessons,
    texts: QuestionTexts,
    memory: SkillMemory,
) -> Action[LessonGetInput, LessonGetResult]:
    async def handler(actor: Actor, asked: LessonGetInput) -> LessonGetResult:
        try:
            session = await sessions.latest(actor)
        except NoActiveProfile:
            raise ActionRefused("no_active_profile") from None
        if session is None:
            return LessonGetResult(session=None)
        lesson = await taught(lessons, actor, session)
        if lesson is None:
            # An adult took it back. The next start gives another one.
            return LessonGetResult(session=None)
        answers = await attempts.of(actor, session.id)
        state = describe(session, lesson, answers, texts, asked.locale)
        if session.ended and state.state == "asking":
            # Another release ended it. It takes no answer, so the child would stay in front of it.
            return LessonGetResult(session=None)
        if state.state != "asking":
            state = state.model_copy(update={"again_on": await memory.next_day(actor)})
        return LessonGetResult(session=state)

    return Action(
        name="lesson_get",
        version=1,
        summary="Get the question that waits for the child of this session, or how their last lesson ended.",
        input_model=LessonGetInput,
        output_model=LessonGetResult,
        required_scopes=frozenset({"practice:use"}),
        risk="read",
        consent_purposes=frozenset(),
        cost_class="free",
        supports_async=False,
        audit_kind="none",
        agent_callable=True,
        handler=handler,
    )
