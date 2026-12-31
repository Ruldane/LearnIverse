"""Who is signed in, and what this session can reach."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from learniverse.kernel.access import Actor
from learniverse.modules.identity.public import SignIn, Workspace, Workspaces
from learniverse.modules.learners.public import Profile, Profiles
from learniverse.transports.http.access import anybody


class Me(BaseModel):
    id: UUID
    # Said apart from `profile`: a child whose profile is out of reach must not look like an adult.
    acting_as: Literal["adult", "learner"]
    workspaces: list[Workspace]
    profile: Profile | None


def create_router(sign_in: SignIn, workspaces: Workspaces, profiles: Profiles) -> APIRouter:
    router = APIRouter(tags=["identity"])
    Person = Annotated[Actor, Depends(anybody(sign_in))]

    @router.get("/me")
    async def me(actor: Person) -> Me:
        if actor.is_learner:
            own = await profiles.of(actor)
            return Me(id=actor.user_id, acting_as="learner", workspaces=[], profile=own[0] if own else None)
        spaces = await workspaces.of(actor)
        return Me(id=actor.user_id, acting_as="adult", workspaces=spaces, profile=None)

    return router
