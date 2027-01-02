"""What an adult allows a child to do with the microphone, and what the page of that child asks."""

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.identity.public import SignIn
from learniverse.modules.learners.public import Allows, Microphone, Microphones
from learniverse.transports.http.access import adult, anybody
from learniverse.transports.http.errors import ApiError

OF_A_FAMILY = "/workspaces/{workspace_id}/microphones"
OF_A_CHILD = "/workspaces/{workspace_id}/profiles/{profile_id}/microphone"


class Choice(BaseModel):
    model_config = ConfigDict(extra="forbid")

    allows: Allows


@dataclass(frozen=True)
class Mine:
    """Not who allowed it, nor when."""

    allows: Allows


def create_router(sign_in: SignIn, microphones: Microphones) -> APIRouter:
    router = APIRouter(tags=["learners"])
    Adult = Annotated[Actor, Depends(adult(sign_in))]

    @router.get(OF_A_FAMILY)
    async def of_a_family(workspace_id: UUID, actor: Adult) -> list[Microphone]:
        return await microphones.of(actor.at(workspace_id))

    @router.put(OF_A_CHILD)
    async def choose(workspace_id: UUID, profile_id: UUID, choice: Choice, actor: Adult) -> Microphone:
        chosen = await microphones.choose(actor.at(workspace_id), profile_id, choice.allows)
        if chosen is None:
            raise ApiError(404, "no_such_profile")
        return chosen

    @router.get("/microphone")
    async def mine(actor: Annotated[Actor, Depends(anybody(sign_in))]) -> Mine:
        """Asked each second while the microphone is open: what an adult takes back closes it."""
        try:
            return Mine(await microphones.mine(actor))
        except NoActiveProfile:
            raise ApiError(409, "no_active_profile") from None

    return router
