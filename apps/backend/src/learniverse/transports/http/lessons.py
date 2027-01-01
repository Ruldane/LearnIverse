"""What a child did, what is remembered of it and what is used today, for an adult of the family."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.identity.public import SignIn
from learniverse.modules.learners.public import Profiles
from learniverse.modules.tutoring.public import (
    LessonRecord,
    LessonRecords,
    PractisedSkill,
    ProblemRecord,
    ProblemRecords,
    TodayForAdults,
    UsedToday,
)
from learniverse.transports.http.profiles import PLACE, of_the_family


def create_router(
    sign_in: SignIn,
    profiles: Profiles,
    records: LessonRecords,
    problems: ProblemRecords,
    today: TodayForAdults,
) -> APIRouter:
    router = APIRouter(tags=["tutoring"])
    Adult = Annotated[Actor, Depends(of_the_family(sign_in, profiles))]

    @router.get(f"{PLACE}/{{profile_id}}/lessons")
    async def of_a_child(profile_id: UUID, actor: Adult) -> list[LessonRecord]:
        return await records.of(actor, profile_id)

    @router.get(f"{PLACE}/{{profile_id}}/skills")
    async def skills_of_a_child(profile_id: UUID, actor: Adult) -> list[PractisedSkill]:
        return await records.skills(actor, profile_id)

    @router.get(f"{PLACE}/{{profile_id}}/problems")
    async def problems_of_a_child(profile_id: UUID, locale: Language, actor: Adult) -> list[ProblemRecord]:
        return await problems.of(actor, profile_id, locale)

    @router.get(f"{PLACE}/{{profile_id}}/today")
    async def used_today(profile_id: UUID, actor: Adult) -> UsedToday:
        return await today.of(actor, profile_id)

    return router
