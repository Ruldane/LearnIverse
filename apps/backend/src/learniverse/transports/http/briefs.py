"""What an adult says about how a child learns."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from learniverse.kernel.access import Actor
from learniverse.modules.identity.public import SignIn
from learniverse.modules.learners.public import (
    Brief,
    BriefChanged,
    Briefs,
    FirstHelp,
    Minutes,
    Pace,
    Profiles,
    SavedBrief,
    Subject,
)
from learniverse.transports.http.access import adult
from learniverse.transports.http.errors import ApiError
from learniverse.transports.http.profiles import PLACE

OF_A_CHILD = f"{PLACE}/{{profile_id}}/briefs"


class Answers(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # The version that the person was reading, null when nothing was written.
    after: UUID | None
    pace: Pace
    first_help: FirstHelp
    minutes: Minutes


def create_router(sign_in: SignIn, profiles: Profiles, briefs: Briefs) -> APIRouter:
    router = APIRouter(tags=["learners"])

    async def in_the_family(
        workspace_id: UUID, profile_id: UUID, actor: Annotated[Actor, Depends(adult(sign_in))]
    ) -> Actor:
        here = actor.at(workspace_id)
        if profile_id not in [profile.id for profile in await profiles.of(here)]:
            raise ApiError(404, "no_such_profile")
        return here

    Adult = Annotated[Actor, Depends(in_the_family)]

    @router.get(OF_A_CHILD)
    async def of_a_child(profile_id: UUID, actor: Adult) -> list[SavedBrief]:
        return await briefs.of(actor, profile_id)

    @router.put(f"{OF_A_CHILD}/{{subject}}")
    async def write(profile_id: UUID, subject: Subject, said: Answers, actor: Adult) -> SavedBrief:
        try:
            brief = Brief(subject, said.pace, said.first_help, said.minutes)
            return await briefs.write(actor, profile_id, brief, said.after)
        except BriefChanged:
            raise ApiError(409, "brief_changed") from None

    @router.delete(f"{OF_A_CHILD}/{{subject}}", status_code=204)
    async def erase(profile_id: UUID, subject: Subject, actor: Adult) -> None:
        await briefs.erase(actor, profile_id, subject)

    return router
