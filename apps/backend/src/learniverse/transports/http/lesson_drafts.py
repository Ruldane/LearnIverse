"""A lesson that a model proposes for one child: an adult asks for it, reads it and decides."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.identity.public import SignIn
from learniverse.modules.learners.public import Profiles
from learniverse.modules.lessons.public import Decision, DraftReading, ReadDraft
from learniverse.transports.http.errors import ApiError
from learniverse.transports.http.profiles import PLACE, of_the_family

OF_A_CHILD = f"{PLACE}/{{profile_id}}/lesson-draft"


class Wish(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: Language


class Decided(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Decision


def create_router(sign_in: SignIn, profiles: Profiles, drafts: DraftReading) -> APIRouter:
    router = APIRouter(tags=["lessons"])
    Adult = Annotated[Actor, Depends(of_the_family(sign_in, profiles))]

    @router.get(OF_A_CHILD)
    async def last(profile_id: UUID, actor: Adult) -> ReadDraft:
        draft = await drafts.last(actor, profile_id)
        if draft is None:
            raise ApiError(404, "no_draft")
        return draft

    @router.post(OF_A_CHILD, status_code=202)
    async def ask(profile_id: UUID, wish: Wish, actor: Adult) -> ReadDraft:
        """The one that is there, unless it failed or was refused."""
        draft = await drafts.ask(actor, profile_id, wish.language)
        if draft is None:
            raise ApiError(404, "no_such_profile")
        return draft

    @router.put(f"{OF_A_CHILD}/{{draft_id}}/decision")
    async def decide(profile_id: UUID, draft_id: UUID, said: Decided, actor: Adult) -> ReadDraft:
        """About the draft that the adult had in front of them. `refused` also takes an accepted one back."""
        draft = await drafts.decide(actor, profile_id, draft_id, said.decision)
        if draft is None:
            raise ApiError(409, "draft_changed")
        return draft

    return router
