"""The sound of an answer or of a line. What was understood goes back to the page of the child."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated, Self

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.kernel.language import Language
from learniverse.modules.identity.public import SignIn
from learniverse.modules.labs.public import FEWEST_PARTS, MOST_PARTS, TURNS, SceneId, Scenes, lines_at
from learniverse.modules.media.public import (
    MOST_LINE_SOUND,
    MOST_SOUND,
    Heard,
    HeardLine,
    MicrophoneClosed,
    NotASound,
    Receive,
    SpokenAnswers,
)
from learniverse.transports.http.access import anybody
from learniverse.transports.http.errors import ApiError
from learniverse.transports.http.reception import Reception

type Parts = Annotated[int, Field(ge=FEWEST_PARTS, le=MOST_PARTS)]


class Pieces(BaseModel):
    """The two pieces that the child compares: what they can say."""

    model_config = ConfigDict(extra="forbid")

    language: Language
    first: Parts
    second: Parts

    @model_validator(mode="after")
    def two_different_pieces(self) -> Self:
        if self.first == self.second:
            raise ValueError("the same piece twice")
        return self


class Passage(BaseModel):
    """Where the child is in a conversation. The server knows which lines can be said there."""

    model_config = ConfigDict(extra="forbid")

    language: Language
    scene: SceneId
    turn: Annotated[int, Field(ge=1, le=TURNS)]


@dataclass(frozen=True)
class Understood:
    heard: Heard


@dataclass(frozen=True)
class UnderstoodLine:
    heard: HeardLine


def create_router(sign_in: SignIn, answers: SpokenAnswers, scenes: Scenes) -> APIRouter:
    router = APIRouter(tags=["media"])
    # A few seconds of sound, from a page that waits. One at a time for each child.
    reception = Reception(at_once=8, silence_s=3, whole_s=10)

    Child = Annotated[Actor, Depends(anybody(sign_in))]

    async def one[T](
        request: Request, actor: Actor, most: int, understand: Callable[[Receive], Awaitable[T]]
    ) -> T:
        try:
            async with reception.place(actor.profile_id or actor.user_id):
                return await understand(lambda: reception.read(request.stream(), most))
        except NoActiveProfile:
            raise ApiError(409, "no_active_profile") from None
        except MicrophoneClosed:
            raise ApiError(403, "microphone_closed") from None
        except NotASound:
            raise ApiError(422, "invalid_request") from None

    @router.post("/microphone/answer")
    async def understand(request: Request, asked: Annotated[Pieces, Query()], actor: Child) -> Understood:
        """Nothing is changed, and neither the sound nor its words are kept. The lesson learns nothing."""
        pieces = asked.language, asked.first, asked.second
        return Understood(
            await one(request, actor, MOST_SOUND, lambda sound: answers.understand(actor, sound, *pieces))
        )

    @router.post("/microphone/line")
    async def understand_line(
        request: Request, asked: Annotated[Passage, Query()], actor: Child
    ) -> UnderstoodLine:
        """Nothing is kept: a rehearsal has no record."""
        lines = lines_at(scenes.all(asked.language), asked.scene, asked.turn)

        def hear(sound: Receive) -> Awaitable[HeardLine]:
            return answers.understand_line(actor, sound, asked.language, lines)

        return UnderstoodLine(await one(request, actor, MOST_LINE_SOUND, hear))

    return router
