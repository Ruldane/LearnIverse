"""A draft as an adult reads it before they decide: all that the child would see, and what it rests on."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.labs.public import Side, longer_part
from learniverse.modules.lessons.domain import Decision, Draft, Lesson, Question, written_by_ai
from learniverse.modules.lessons.ports import Drafts, Facts, QuestionTexts


@dataclass(frozen=True)
class SolvedQuestion:
    """For an adult only: `longer` is the right answer."""

    scene: str
    first: int
    second: int
    statement: str
    longer: Side


@dataclass(frozen=True)
class ReadExplanation:
    text: str
    # The facts that the model named. Empty when we no longer have them.
    rests_on: list[str]
    # The same for the pages to which an adult had agreed.
    pages: list[str]


@dataclass(frozen=True)
class ReadLesson:
    objective: str
    explanations: list[ReadExplanation]
    example: SolvedQuestion
    parts: list[list[SolvedQuestion]]


@dataclass(frozen=True)
class ReadDraft:
    id: UUID
    language: Language
    asked_at: datetime
    state: Literal["queued", "running", "completed", "failed"]
    failure: str | None
    decision: Decision | None
    # No model wrote it: it is the answer that we invented for the trials. None before it is written.
    invented: bool | None
    # How many pages from school it was asked with.
    pages: int
    lesson: ReadLesson | None


class DraftReading:
    """The caller checks before that the child is in the family of this adult."""

    def __init__(self, drafts: Drafts, facts: Facts, questions: QuestionTexts) -> None:
        self._drafts = drafts
        self._facts = facts
        self._questions = questions

    async def last(self, actor: Actor, profile_id: UUID) -> ReadDraft | None:
        return self._read(await self._drafts.last(actor, profile_id))

    async def ask(self, actor: Actor, profile_id: UUID, language: Language) -> ReadDraft | None:
        return self._read(await self._drafts.ask(actor, profile_id, language))

    async def decide(
        self, actor: Actor, profile_id: UUID, draft_id: UUID, decision: Decision
    ) -> ReadDraft | None:
        return self._read(await self._drafts.decide(actor, profile_id, draft_id, decision))

    def _read(self, draft: Draft | None) -> ReadDraft | None:
        if draft is None:
            return None
        return ReadDraft(
            id=draft.id,
            language=draft.language,
            asked_at=draft.asked_at,
            state=draft.state,
            failure=draft.failure,
            decision=draft.decision,
            invented=not written_by_ai(draft.model) if draft.model else None,
            pages=draft.pages,
            lesson=self._lesson(draft.lesson, draft) if draft.lesson else None,
        )

    def _lesson(self, lesson: Lesson, draft: Draft) -> ReadLesson:
        language = draft.language
        facts = {f"fact:{fact.name}": fact.text for fact in self._facts.of(language)}
        pages = {f"page:{agreement}": text for agreement, text in draft.page_texts.items()}
        return ReadLesson(
            objective=lesson.objective,
            explanations=[
                ReadExplanation(
                    one.text,
                    rests_on=[facts[name] for name in one.evidence if name in facts],
                    pages=[pages[name] for name in one.evidence if name in pages],
                )
                for one in lesson.explanations
            ],
            example=self._solved(Question("strips", *lesson.example), language),
            parts=[[self._solved(one, language) for one in part.questions] for part in lesson.parts],
        )

    def _solved(self, one: Question, language: Language) -> SolvedQuestion:
        statement = self._questions.of(one, language)
        return SolvedQuestion(one.scene, one.first, one.second, statement, longer_part(one.first, one.second))
