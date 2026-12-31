"""The spaces of an adult."""

from typing import Annotated

from fastapi import APIRouter, Depends

from learniverse.kernel.access import Actor
from learniverse.modules.identity.public import SignIn, Workspace, Workspaces
from learniverse.transports.http.access import adult
from learniverse.transports.http.errors import ApiError


def create_router(sign_in: SignIn, workspaces: Workspaces) -> APIRouter:
    router = APIRouter(tags=["identity"])
    Adult = Annotated[Actor, Depends(adult(sign_in))]

    @router.post("/workspaces")
    async def open_family(actor: Adult) -> Workspace:
        """Open the family space of this person, or find the one that exists."""
        await workspaces.open_family(actor)
        family = next((space for space in await workspaces.of(actor) if space.kind == "family"), None)
        if family is None:
            raise ApiError(409, "family_left")
        return family

    return router
