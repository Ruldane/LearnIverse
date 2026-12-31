"""The profiles of a space, and giving the browser to one child."""

from collections.abc import Awaitable, Callable
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import Unavailable
from learniverse.modules.identity.public import SignIn
from learniverse.modules.learners.public import (
    AliasTaken,
    InvalidAlias,
    NoSuchSpace,
    Profile,
    Profiles,
    clean_alias,
)
from learniverse.transports.http.access import SessionCookie, adult
from learniverse.transports.http.errors import ApiError
from learniverse.transports.http.pages import home, keep_session, known

PLACE = "/workspaces/{workspace_id}/profiles"


class NewProfile(BaseModel):
    # The exact rule is `clean_alias`. This one only refuses to work on a huge text.
    alias: str = Field(max_length=200)


def of_the_family(sign_in: SignIn, profiles: Profiles) -> Callable[..., Awaitable[Actor]]:
    """The adult, in the space that the address names, when the child that it names is there."""

    async def in_the_family(
        workspace_id: UUID, profile_id: UUID, actor: Annotated[Actor, Depends(adult(sign_in))]
    ) -> Actor:
        here = actor.at(workspace_id)
        if profile_id not in [profile.id for profile in await profiles.of(here)]:
            raise ApiError(404, "no_such_profile")
        return here

    return in_the_family


def create_router(sign_in: SignIn, profiles: Profiles, public_url: str) -> APIRouter:
    router = APIRouter(tags=["learners"])
    _add_list(router, sign_in, profiles)
    _add_door(router, sign_in, profiles, public_url)
    return router


def _add_list(router: APIRouter, sign_in: SignIn, profiles: Profiles) -> None:
    Adult = Annotated[Actor, Depends(adult(sign_in))]

    @router.get(PLACE)
    async def of_a_space(workspace_id: UUID, actor: Adult) -> list[Profile]:
        return await profiles.of(actor.at(workspace_id))

    @router.post(PLACE, status_code=201)
    async def add(workspace_id: UUID, new: NewProfile, actor: Adult) -> Profile:
        try:
            return await profiles.add(actor.at(workspace_id), clean_alias(new.alias))
        except InvalidAlias:
            raise ApiError(422, "alias_invalid") from None
        except AliasTaken:
            raise ApiError(409, "alias_taken") from None
        except NoSuchSpace:
            raise ApiError(404, "no_such_space") from None


def _add_door(router: APIRouter, sign_in: SignIn, profiles: Profiles, public_url: str) -> None:
    @router.post(f"{PLACE}/{{profile_id}}/enter")
    async def enter(
        workspace_id: UUID, profile_id: UUID, lang: str = "", session: SessionCookie = ""
    ) -> RedirectResponse:
        """Sent by a form, so the whole page starts again and keeps nothing that the adult was reading."""
        language = known(lang)
        try:
            actor = await sign_in.actor_of(session)
            if actor is None or actor.is_learner:
                return home(language)
            if profile_id not in [profile.id for profile in await profiles.of(actor.at(workspace_id))]:
                return home(language, "profile", "unavailable")
            token = await sign_in.enter(session, workspace_id, profile_id)
        except Unavailable as error:
            return home(language, "profile", "unavailable", error)
        response = home(language)
        if token:
            keep_session(response, public_url, token)
        return response
