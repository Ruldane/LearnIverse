"""A child chooses who helps them to start. On the page only: the catalog cannot protect a change yet."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.identity.public import SignIn
from learniverse.modules.teachers.public import ChosenTeachers, TeacherId
from learniverse.transports.http.access import anybody
from learniverse.transports.http.errors import ApiError


class Choice(BaseModel):
    model_config = ConfigDict(extra="forbid")

    teacher: TeacherId


def create_router(sign_in: SignIn, chosen: ChosenTeachers) -> APIRouter:
    router = APIRouter(tags=["teachers"])
    Person = Annotated[Actor, Depends(anybody(sign_in))]

    @router.put("/teacher", status_code=204)
    async def choose(choice: Choice, actor: Person) -> None:
        try:
            await chosen.choose(actor, choice.teacher)
        except NoActiveProfile:
            raise ApiError(409, "no_active_profile") from None

    return router
