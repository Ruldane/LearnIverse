"""A passage of a page, read aloud by our own voice, for whoever is signed in."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict, Field

from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.identity.public import SignIn
from learniverse.modules.media.public import MOST_LETTERS, Speaker
from learniverse.transports.http.access import anybody
from learniverse.transports.http.errors import NO_STORE


class Passage(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    # In the body: an address is written in logs and in the history of the browser.
    text: Annotated[str, Field(min_length=1, max_length=MOST_LETTERS)]
    language: Language


def create_router(sign_in: SignIn, speaker: Speaker) -> APIRouter:
    router = APIRouter(tags=["media"])

    @router.post("/speech", response_class=Response)
    async def read_aloud(passage: Passage, _: Annotated[Actor, Depends(anybody(sign_in))]) -> Response:
        """Nothing is changed, and neither the words nor the sound are kept."""
        sound = await speaker.say(passage.text, passage.language)
        return Response(sound, media_type="audio/wav", headers=NO_STORE)

    return router
