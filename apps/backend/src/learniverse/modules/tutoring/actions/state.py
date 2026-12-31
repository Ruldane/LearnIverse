"""What the actions of a lesson say about it."""

from typing import Literal
from uuid import UUID

from pydantic import Field

from learniverse.actions.catalog import Contract
from learniverse.kernel.language import Language
from learniverse.modules.assessment.public import Answers, Explanation, Observation
from learniverse.modules.lessons.public import UNIT_FRACTIONS, QuestionTexts, Scene
from learniverse.modules.tutoring.application import place_after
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


def describe(session: Session, answers: Answers, texts: QuestionTexts, language: Language) -> LessonState:
    observed = answers.observed
    place = place_after(UNIT_FRACTIONS, observed, session.help_turn)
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
    )
