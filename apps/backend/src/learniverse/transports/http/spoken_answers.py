"""The sound of an answer, for the child who is learning. What was understood goes back to their page."""

from dataclasses import dataclass
from typing import Annotated, Self

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.kernel.language import Language
from learniverse.modules.identity.public import SignIn
from learniverse.modules.labs.public import FEWEST_PARTS, MOST_PARTS
from learniverse.modules.media.public import (
    MOST_SOUND,
    Heard,
    MicrophoneClosed,
    NotASound,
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


@dataclass(frozen=True)
class Understood:
    heard: Heard


def create_router(sign_in: SignIn, answers: SpokenAnswers) -> APIRouter:
    router = APIRouter(tags=["media"])
    # A few seconds of sound, from a page that waits. One at a time for each child.
    reception = Reception(at_once=8, silence_s=3, whole_s=10)

    @router.post("/microphone/answer")
    async def understand(
        request: Request,
        asked: Annotated[Pieces, Query()],
        actor: Annotated[Actor, Depends(anybody(sign_in))],
    ) -> Understood:
        """Nothing is changed, and neither the sound nor its words are kept. The lesson learns nothing."""

        async def sound() -> bytes:
            return await reception.read(request.stream(), MOST_SOUND)

        try:
            async with reception.place(actor.profile_id or actor.user_id):
                heard = await answers.understand(actor, sound, asked.language, asked.first, asked.second)
        except NoActiveProfile:
            raise ApiError(409, "no_active_profile") from None
        except MicrophoneClosed:
            raise ApiError(403, "microphone_closed") from None
        except NotASound:
            raise ApiError(422, "invalid_request") from None
        return Understood(heard)

    return router
