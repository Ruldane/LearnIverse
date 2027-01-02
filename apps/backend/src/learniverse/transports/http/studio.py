"""The conversations that a child can rehearse. They are ours, and the same for everybody."""

from typing import Annotated

from fastapi import APIRouter, Depends

from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.identity.public import SignIn
from learniverse.modules.labs.public import Scene, Scenes
from learniverse.transports.http.access import anybody


def create_router(sign_in: SignIn, scenes: Scenes) -> APIRouter:
    router = APIRouter(tags=["labs"])

    @router.get("/studio/scenes")
    async def all_of_them(language: Language, _: Annotated[Actor, Depends(anybody(sign_in))]) -> list[Scene]:
        """Whole, with each line and its note: no line is right, so there is nothing to hide."""
        return scenes.all(language)

    return router
