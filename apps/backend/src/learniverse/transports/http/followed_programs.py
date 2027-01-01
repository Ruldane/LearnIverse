"""Which school program a child follows, said by an adult of the family."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from learniverse.kernel.access import Actor
from learniverse.modules.curriculum.public import Grades, GradeThere
from learniverse.modules.identity.public import SignIn
from learniverse.modules.learners.public import (
    WITHOUT_GRADE,
    FollowedProgram,
    FollowedPrograms,
    Profiles,
    ProgramChanged,
)
from learniverse.transports.http.access import adult
from learniverse.transports.http.errors import ApiError
from learniverse.transports.http.profiles import PLACE, of_the_family

OF_A_CHILD = f"{PLACE}/{{profile_id}}/programs"
# The only subject whose texts were read.
WithGrades = Literal["mathematics"]


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # The version that the person was reading, null when nothing was written.
    after: UUID | None
    follows: str = Field(max_length=40)


def create_router(
    sign_in: SignIn, profiles: Profiles, grades: Grades, followed: FollowedPrograms
) -> APIRouter:
    router = APIRouter(tags=["learners"])
    Adult = Annotated[Actor, Depends(of_the_family(sign_in, profiles))]

    @router.get("/grades", dependencies=[Depends(adult(sign_in))])
    async def to_choose() -> list[GradeThere]:
        return grades.all()

    @router.get(OF_A_CHILD)
    async def of_a_child(profile_id: UUID, actor: Adult) -> list[FollowedProgram]:
        return await followed.of(actor, profile_id)

    @router.put(f"{OF_A_CHILD}/{{subject}}")
    async def write(profile_id: UUID, subject: WithGrades, said: Answer, actor: Adult) -> FollowedProgram:
        if said.follows not in WITHOUT_GRADE and not grades.has(said.follows):
            raise ApiError(422, "no_such_grade")
        try:
            return await followed.write(actor, profile_id, subject, said.follows, said.after)
        except ProgramChanged:
            raise ApiError(409, "program_changed") from None

    @router.delete(f"{OF_A_CHILD}/{{subject}}", status_code=204)
    async def erase(profile_id: UUID, subject: WithGrades, actor: Adult) -> None:
        await followed.erase(actor, profile_id, subject)

    return router
