"""From what an adult chose to a lesson that code accepts, in two orders at most. See ADR 0045."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from learniverse.ai.context.compiler import Compiled, NoEvidence, Passage, Trace, compiled
from learniverse.ai.context.wanted import Wanted
from learniverse.ai.gateway.asking import Misshapen, Ready, Told, asking
from learniverse.ai.gateway.contracts import Gateway
from learniverse.ai.prompts.loading import prompt
from learniverse.ai.writer.repairs import repairs
from learniverse.modules.lessons.public import BadDraft, Lesson, LessonDraft, checked


class Written(BaseModel):
    """What the model answers. One field, so that it cannot say yes and no."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    lesson: LessonDraft | None = Field(
        description="Null when the material does not say enough to explain the idea."
    )


@dataclass(frozen=True)
class Drafted:
    """Code accepts it. No child reads it before a person did."""

    lesson: Lesson
    model: str
    prompt: str
    trace: Trace
    repaired: bool


@dataclass(frozen=True)
class NotWritten:
    """`not_usable` is two wrong drafts. Only `unavailable` is worth trying later."""

    why: Literal["needs_evidence", "not_usable", "refused", "incomplete", "unavailable", "unknown"]


class Writer:
    def __init__(self) -> None:
        self._prompt = prompt("writer/v1")

    async def write(
        self,
        step: Callable[[str], Gateway],
        want: Wanted,
        passages: Sequence[Passage],
        only_for: str | None = None,
    ) -> Drafted | NotWritten:
        """`step` gives the gateway for one order, by its name: each one has its own receipt."""
        again: list[str] = []
        for name in ("write", "repair"):
            try:
                made = compiled(self._prompt, want, passages, Written, uuid4(), again, only_for)
            except NoEvidence:
                return NotWritten("needs_evidence")
            told = _judged(made, await asking(step(name), made.order, Written), repaired=name == "repair")
            if not isinstance(told, list):
                return told
            again = repairs(told)
        return NotWritten("not_usable")


def _judged(made: Compiled, told: Told[Written], *, repaired: bool) -> Drafted | NotWritten | list[str]:
    """A list is what is wrong with a draft."""
    if isinstance(told, Misshapen):
        return told.wrong
    if not isinstance(told, Ready):
        return NotWritten(told.state)
    if told.value.lesson is None:
        return NotWritten("needs_evidence")
    try:
        lesson = checked(told.value.lesson, made.trace.handles)
    except BadDraft as bad:
        return bad.wrong
    # A handle means nothing after its order.
    named = [
        replace(one, evidence=tuple(made.trace.handles[handle] for handle in one.evidence))
        for one in lesson.explanations
    ]
    lesson = replace(lesson, explanations=tuple(named))
    return Drafted(lesson, told.model, made.order.prompt, made.trace, repaired)
