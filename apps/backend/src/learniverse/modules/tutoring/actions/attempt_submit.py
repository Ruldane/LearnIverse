"""The child of the session answers the question that waits for them. Code judges."""

from uuid import UUID

from pydantic import Field

from learniverse.actions.catalog import Action, Change
from learniverse.actions.dispatcher import ActionRefused
from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.assessment.public import Answer, Answers, Attempt, Attempts, observe
from learniverse.modules.labs.public import longer_part
from learniverse.modules.lessons.public import AcceptedLessons, QuestionTexts
from learniverse.modules.tutoring.actions.state import LessonState, describe
from learniverse.modules.tutoring.application.lessons import SkillMemory, place_after, taught
from learniverse.modules.tutoring.ports import Sessions


class AttemptSubmitInput(Change):
    """What the child said, and to which question. Never whether it is right."""

    session_id: UUID = Field(description="As given by `lesson_start` or `lesson_get`.")
    turn: int = Field(ge=1, le=20, description="As given with the question.")
    answer: Answer = Field(
        description="What the child said, not your own answer: the one with the longer part, or `unsure`."
    )
    locale: Language = Field(description="Language of the next question.")


def attempt_submit(
    sessions: Sessions,
    attempts: Attempts,
    lessons: AcceptedLessons,
    texts: QuestionTexts,
    memory: SkillMemory,
) -> Action[AttemptSubmitInput, LessonState]:
    async def handler(actor: Actor, asked: AttemptSubmitInput) -> LessonState:
        # Held until the answer is kept: two answers to one question never both count.
        session = await sessions.hold(actor, asked.session_id)
        lesson = await taught(lessons, actor, session) if session else None
        if session is None or lesson is None:
            raise ActionRefused("question_changed")
        observed = (await attempts.of(actor, session.id)).observed
        place = place_after(lesson.parts, observed, session.help_turn)
        question = place.question
        if question is None or asked.turn != len(observed) + 1:
            raise ActionRefused("question_changed")
        right = longer_part(question.first, question.second)
        observation = observe(asked.answer, right, helped=place.helped)
        await attempts.add(
            actor,
            Attempt(
                session.id,
                asked.turn,
                question.scene,
                question.first,
                question.second,
                place.helped,
                asked.answer,
                observation,
            ),
        )
        state = describe(session, lesson, Answers([*observed, observation]), texts, asked.locale)
        if state.state == "asking":
            return state
        await sessions.end(actor, session.id)
        return state.model_copy(update={"again_on": await memory.next_day(actor)})

    return Action(
        name="attempt_submit",
        version=1,
        summary="Send what the child of this session answered to the question that waits for them.",
        input_model=AttemptSubmitInput,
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
