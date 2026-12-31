"""An adult chooses the child that their assistants can act for."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from learniverse.kernel.access import Actor
from learniverse.modules.identity.public import Assistants, SignIn
from learniverse.modules.learners.public import Profiles
from learniverse.transports.http.access import adult
from learniverse.transports.http.profiles import PLACE, of_the_family


class Opened(BaseModel):
    profile_id: UUID | None


def create_router(sign_in: SignIn, profiles: Profiles, assistants: Assistants) -> APIRouter:
    router = APIRouter(tags=["identity"])
    Adult = Annotated[Actor, Depends(adult(sign_in))]

    @router.get("/assistant")
    async def opened(actor: Adult) -> Opened:
        return Opened(profile_id=await assistants.profile_of(actor))

    @router.put(f"{PLACE}/{{profile_id}}/assistant", status_code=204)
    async def open_to(
        profile_id: UUID, actor: Annotated[Actor, Depends(of_the_family(sign_in, profiles))]
    ) -> None:
        await assistants.open_to(actor, profile_id)

    @router.delete("/assistant", status_code=204)
    async def close(actor: Adult) -> None:
        await assistants.close(actor)

    return router
