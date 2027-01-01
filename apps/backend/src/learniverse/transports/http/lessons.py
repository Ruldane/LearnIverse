"""What a child did in their last lessons, and what is remembered of it, for an adult of the family."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from learniverse.kernel.access import Actor
from learniverse.modules.identity.public import SignIn
from learniverse.modules.learners.public import Profiles
from learniverse.modules.tutoring.public import LessonRecord, LessonRecords, PractisedSkill
from learniverse.transports.http.profiles import PLACE, of_the_family


def create_router(sign_in: SignIn, profiles: Profiles, records: LessonRecords) -> APIRouter:
    router = APIRouter(tags=["tutoring"])

    @router.get(f"{PLACE}/{{profile_id}}/lessons")
    async def of_a_child(
        profile_id: UUID, actor: Annotated[Actor, Depends(of_the_family(sign_in, profiles))]
    ) -> list[LessonRecord]:
        return await records.of(actor, profile_id)

    @router.get(f"{PLACE}/{{profile_id}}/skills")
    async def skills_of_a_child(
        profile_id: UUID, actor: Annotated[Actor, Depends(of_the_family(sign_in, profiles))]
    ) -> list[PractisedSkill]:
        return await records.skills(actor, profile_id)

    return router
