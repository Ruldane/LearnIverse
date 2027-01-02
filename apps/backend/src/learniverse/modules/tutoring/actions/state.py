"""What the actions of a lesson say about it."""

from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import Field

from learniverse.actions.catalog import Contract
from learniverse.kernel.language import Language
from learniverse.modules.assessment.public import Answers, Explanation, Observation
from learniverse.modules.labs.public import Side, longer_part
from learniverse.modules.lessons.public import Accepted, QuestionTexts, Scene
from learniverse.modules.tutoring.application.lessons import Taught, place_after
from learniverse.modules.tutoring.ports import Session

LessonName = Literal["unit_fractions"]


class AskedQuestion(Contract):
    """Two equal wholes, each one cut into equal parts. It never says which answer is right."""

    scene: Scene = Field(description="What is cut.")
    first: int = Field(description="Number of equal parts of the first one.")
    second: int = Field(description="Number of equal parts of the second one.")
    statement: str = Field(description="What to ask the child, word for word.")
    help: Literal["none", "strips"] = Field(
        description="`strips`: show two strips of the same length, cut into these parts, one above the other."
    )
    # A default for the answers that the previous release kept, see ADR 0017.
    help_asked: bool = Field(
        default=False,
        description="`true`: the child asked for it before answering. `false`: it follows a difficulty.",
    )


class SolvedExample(Contract):
    """Solved for the child. No question of the lesson uses these two numbers."""

    first: int = Field(description="Number of equal parts of the first strip.")
    second: int = Field(description="Number of equal parts of the second strip, of the same length.")
    longer: Side = Field(description="The one with the longer part.")


class Presentation(Contract):
    """What to tell the child before the first question. An adult accepted it."""

    # A default for the answers that the previous release kept, see ADR 0017. No AI had written one.
    by_ai: bool = Field(
        default=False,
        description="`true`: an AI wrote these texts and chose the numbers. Say it to the child, once.",
    )
    language: Language = Field(description="Language of these texts. It can differ from the question.")
    objective: str = Field(description="What the child will be able to do.")
    explanations: list[str] = Field(description="Give them word for word, in this order.")
    example: SolvedExample


class LessonState(Contract):
    """Where the child is. The same words as the page."""

    session_id: UUID
    lesson: LessonName
    turn: int = Field(description="Number of the answer that is expected.")
    state: Literal["asking", "done", "to_see_again"] = Field(
        description="`done`: found without help. `to_see_again`: the lesson ended before that."
    )
    last: Observation | None = Field(
        description="What was observed in the last answer. `not_observed`: the child did not know."
    )
    question: AskedQuestion | None = Field(description="None when the lesson has ended.")
    # A default for the answers that the previous release kept, see ADR 0017.
    explanation: Literal["none", "waiting"] | Explanation = Field(
        default="none",
        description="`waiting`: after this wrong answer, the child may say how they chose, or say nothing. "
        "Then what they said. It is their own word, never a conclusion about them.",
    )
    # A default for the answers that the previous release kept, see ADR 0017.
    presentation: Presentation | None = Field(
        default=None, description="None for the lesson that comes with the application."
    )
    # A default for the answers that the previous release kept, see ADR 0017.
    again_on: date | None = Field(
        default=None,
        description="When the lesson has ended: from this day, doing it again shows whether it stays. "
        "Earlier is allowed. None when no day is known.",
    )
    # A default for the answers that the previous release kept, see ADR 0017.
    found: int = Field(
        default=0,
        ge=0,
        description="Number of questions found since the start of this lesson, with help or without.",
    )


def _presentation(accepted: Accepted) -> Presentation:
    """Without the sources: they are for the adult."""
    first, second = accepted.lesson.example
    return Presentation(
        by_ai=accepted.by_ai,
        language=accepted.language,
        objective=accepted.lesson.objective,
        explanations=[one.text for one in accepted.lesson.explanations],
        example=SolvedExample(first=first, second=second, longer=longer_part(first, second)),
    )


def describe(
    session: Session, lesson: Taught, answers: Answers, texts: QuestionTexts, language: Language
) -> LessonState:
    observed = answers.observed
    place = place_after(lesson.parts, observed, session.help_turn)
    asked = None
    if question := place.question:
        asked = AskedQuestion(
            scene=question.scene,
            first=question.first,
            second=question.second,
            statement=texts.of(question, language),
            help="strips" if place.helped else "none",
            help_asked=place.help_asked,
        )
    last = observed[-1] if observed else None
    # Only when the same question comes back: not when the next one has help that was asked.
    explained = last == "incorrect" and place.helped and not place.help_asked
    return LessonState(
        session_id=session.id,
        lesson="unit_fractions",
        turn=len(observed) + 1,
        state="asking" if asked else "done" if place.reached else "to_see_again",
        last=last,
        question=asked,
        explanation=(answers.explanation or "waiting") if explained else "none",
        presentation=_presentation(lesson.accepted) if lesson.accepted else None,
        found=answers.found,
    )
