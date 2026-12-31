"""Who is signed in, and the spaces this person can enter."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from learniverse.modules.identity.public import SignIn, Workspace, Workspaces
from learniverse.transports.http.auth import SessionCookie
from learniverse.transports.http.errors import ApiError


class Me(BaseModel):
    id: UUID
    workspaces: list[Workspace]


def create_router(sign_in: SignIn, workspaces: Workspaces) -> APIRouter:
    router = APIRouter(tags=["identity"])

    async def signed_in(session: SessionCookie = "") -> UUID:
        user_id = await sign_in.user_of(session)
        if user_id is None:
            raise ApiError(401, "not_signed_in")
        return user_id

    Person = Annotated[UUID, Depends(signed_in)]

    @router.get("/me")
    async def me(person: Person) -> Me:
        return Me(id=person, workspaces=await workspaces.of(person))

    @router.post("/workspaces")
    async def open_family(person: Person) -> Workspace:
        """Open the family space of this person, or find the one that exists."""
        await workspaces.open_family(person)
        family = next((space for space in await workspaces.of(person) if space.kind == "family"), None)
        if family is None:
            raise ApiError(409, "family_left")
        return family

    return router
