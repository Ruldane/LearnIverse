"""The child of the session starts a lesson, or goes on with the one that is open."""

from pydantic import Field

from learniverse.actions.catalog import Action, Change
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.kernel.language import Language
from learniverse.modules.assessment.public import Attempts
from learniverse.modules.lessons.public import AcceptedLessons, QuestionTexts
from learniverse.modules.tutoring.actions.state import LessonName, LessonState, describe
from learniverse.modules.tutoring.application import Starts, taught
from learniverse.modules.tutoring.ports import Session, Sessions


class LessonStartInput(Change):
    """The lesson and the language: the session says which child."""

    lesson: LessonName = Field(description="`unit_fractions`: compare one part of two equal wholes.")
    locale: Language = Field(description="Language of the question.")


def lesson_start(
    sessions: Sessions, attempts: Attempts, lessons: AcceptedLessons, texts: QuestionTexts, starts: Starts
) -> Action[LessonStartInput, LessonState]:
    async def open_one(actor: Actor) -> Session:
        # The path counts without an accepted lesson only: that one is done as the adult read it.
        return await sessions.open(actor, await lessons.current(actor), await starts.of(actor))

    async def handler(actor: Actor, asked: LessonStartInput) -> LessonState:
        try:
            session = await open_one(actor)
        except NoActiveProfile:
            raise ActionRefused("no_active_profile") from None
        lesson = await taught(lessons, actor, session)
        if lesson is None:
            # An adult took back the one that was open, or a later release wrote it. Its answers stay.
            await sessions.end(actor, session.id)
            session = await open_one(actor)
            lesson = await taught(lessons, actor, session)
        if lesson is None:
            raise ActionRefused("question_changed")
        return describe(session, lesson, await attempts.of(actor, session.id), texts, asked.locale)

    return Action(
        name="lesson_start",
        version=1,
        summary="Start a lesson for the child of this session, or go on with the one that is open. "
        "Tell the child first: the adults of the family can read the answers.",
        input_model=LessonStartInput,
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
