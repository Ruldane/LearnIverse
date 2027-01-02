"""The door of a family to the web, and the addresses that an adult gives for one child."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from learniverse.kernel.access import Actor
from learniverse.modules.identity.public import SignIn
from learniverse.modules.ingest.public import (
    Door,
    Doors,
    Import,
    Imports,
    Opens,
    TooManyToday,
    WebClosed,
    given_address,
)
from learniverse.modules.learners.public import Profiles
from learniverse.transports.http.access import adult
from learniverse.transports.http.documents import OF_A_CHILD
from learniverse.transports.http.errors import ApiError
from learniverse.transports.http.profiles import of_the_family

DOOR = "/workspaces/{workspace_id}/web"
GIVEN = f"{OF_A_CHILD}/imports"


class Choice(BaseModel):
    model_config = ConfigDict(extra="forbid")

    opens: Opens


class Given(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # The exact rule is `given_address`. This one only refuses to work on a huge text.
    address: Annotated[str, Field(max_length=8000), AfterValidator(given_address)]


def create_router(sign_in: SignIn, profiles: Profiles, doors: Doors, imports: Imports) -> APIRouter:
    router = APIRouter(tags=["ingest"])
    _add_door(router, sign_in, doors)
    _add_imports(router, sign_in, profiles, imports)
    return router


def _add_door(router: APIRouter, sign_in: SignIn, doors: Doors) -> None:
    Adult = Annotated[Actor, Depends(adult(sign_in))]

    def here(door: Door | None) -> Door:
        if door is None:
            raise ApiError(404, "no_such_space")
        return door

    @router.get(DOOR)
    async def door(workspace_id: UUID, actor: Adult) -> Door:
        return here(await doors.of(actor.at(workspace_id)))

    @router.put(DOOR)
    async def choose(workspace_id: UUID, choice: Choice, actor: Adult) -> Door:
        return here(await doors.choose(actor.at(workspace_id), choice.opens))


def _add_imports(router: APIRouter, sign_in: SignIn, profiles: Profiles, imports: Imports) -> None:
    Adult = Annotated[Actor, Depends(of_the_family(sign_in, profiles))]

    @router.get(GIVEN)
    async def of_a_child(profile_id: UUID, actor: Adult) -> list[Import]:
        return await imports.of(actor, profile_id)

    @router.post(GIVEN, status_code=202)
    async def ask(profile_id: UUID, given: Given, actor: Adult) -> Import:
        """The same one while it waits. A new one after a failure, or once it is done."""
        try:
            return await imports.ask(actor, profile_id, given.address)
        except WebClosed:
            raise ApiError(409, "web_closed") from None
        except TooManyToday:
            raise ApiError(409, "too_many_today") from None

    @router.delete(f"{GIVEN}/{{import_id}}", status_code=204)
    async def forget(profile_id: UUID, import_id: UUID, actor: Adult) -> None:
        """Nothing happens when a document came: it says where it comes from, and both go together."""
        await imports.forget(actor, profile_id, import_id)
