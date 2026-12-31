"""Who sends this request, and what a child cannot do."""

from collections.abc import Awaitable, Callable
from typing import Annotated, Protocol

from fastapi import Cookie

from learniverse.kernel.access import Actor
from learniverse.modules.identity.public import SignIn
from learniverse.transports.http.errors import ApiError
from learniverse.transports.http.pages import SESSION

SessionCookie = Annotated[str, Cookie(alias=SESSION)]
Check = Callable[[str], Awaitable[Actor]]


class Sessions(Protocol):
    async def actor_of(self, token: str, /) -> Actor | None: ...


def anybody(sign_in: Sessions) -> Check:
    async def signed_in(session: SessionCookie = "") -> Actor:
        actor = await sign_in.actor_of(session)
        if actor is None:
            raise ApiError(401, "not_signed_in")
        return actor

    return signed_in


def adult(sign_in: SignIn) -> Check:
    find = anybody(sign_in)

    async def not_a_learner(session: SessionCookie = "") -> Actor:
        actor = await find(session)
        if actor.is_learner:
            raise ApiError(403, "adult_only")
        return actor

    return not_a_learner
