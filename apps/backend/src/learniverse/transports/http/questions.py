"""The question that a child writes in the lesson. It is a route of the page only, see `docs/mcp/scope.md`."""

from dataclasses import dataclass
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, StringConstraints

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.kernel.language import Language
from learniverse.modules.identity.public import SignIn
from learniverse.modules.tutoring.public import MOST_LETTERS, InDanger, Questions
from learniverse.transports.http.access import anybody
from learniverse.transports.http.errors import ApiError
from learniverse.transports.http.reception import Reception

type Written = Annotated[
    str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=MOST_LETTERS)
]


class Asked(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: Language
    text: Written


@dataclass(frozen=True)
class Danger:
    told: bool
    kind: Literal["danger"] = "danger"


@dataclass(frozen=True)
class Answer:
    text: str
    sad: bool
    kind: Literal["answer"] = "answer"


@dataclass(frozen=True)
class NoAnswer:
    sad: bool
    kind: Literal["no_answer"] = "no_answer"


def create_router(sign_in: SignIn, questions: Questions) -> APIRouter:
    router = APIRouter(tags=["tutoring"])
    # One question at a time for each child, so that nobody alone keeps the reader of meanings busy.
    reception = Reception(at_once=30)

    @router.post("/question")
    async def ask(
        asked: Asked, actor: Annotated[Actor, Depends(anybody(sign_in))]
    ) -> Danger | Answer | NoAnswer:
        """What is written is kept nowhere. A danger tells the owner of the application."""
        try:
            async with reception.place(actor.profile_id or actor.user_id):
                told = await questions.ask(actor, asked.language, asked.text)
        except NoActiveProfile:
            raise ApiError(409, "no_active_profile") from None
        if isinstance(told, InDanger):
            return Danger(told.told)
        return NoAnswer(told.sad) if told.text is None else Answer(told.text, told.sad)

    return router
