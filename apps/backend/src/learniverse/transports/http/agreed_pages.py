"""The pages of one child that may be sent to a provider: an adult says yes to each one, and takes it back."""

from collections.abc import Awaitable
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from learniverse.kernel.access import Actor
from learniverse.modules.identity.public import SignIn
from learniverse.modules.ingest.public import MOST_PAGES
from learniverse.modules.learners.public import Profiles
from learniverse.modules.lessons.public import (
    AgreedPage,
    AgreedPages,
    NoRoom,
    NoSuchPage,
    PageChanged,
    PageSeen,
)
from learniverse.transports.http.errors import ApiError
from learniverse.transports.http.profiles import PLACE, of_the_family

OF_A_CHILD = f"{PLACE}/{{profile_id}}/lesson-pages"
# Far more than can leave: a page that is too long is refused for that reason, and an adult reads it.
MOST_LETTERS = 100_000


class Yes(BaseModel):
    """What the adult had in front of them: the page, its words, and the name of who receives them."""

    model_config = ConfigDict(extra="forbid")

    document_id: UUID
    reading_id: UUID
    page: Annotated[int, Field(ge=0, lt=MOST_PAGES)]
    text: Annotated[str, Field(min_length=1, max_length=MOST_LETTERS)]
    recipient: Annotated[str, Field(min_length=1, max_length=100)]


class PagesForLessons(BaseModel):
    # Who would receive them today.
    recipient: str
    pages: list[AgreedPage]


def create_router(sign_in: SignIn, profiles: Profiles, agreed: AgreedPages, recipient: str) -> APIRouter:
    router = APIRouter(tags=["lessons"])
    Adult = Annotated[Actor, Depends(of_the_family(sign_in, profiles))]

    async def told(pages: Awaitable[list[AgreedPage]]) -> PagesForLessons:
        return PagesForLessons(recipient=recipient, pages=await pages)

    @router.get(OF_A_CHILD)
    async def every(profile_id: UUID, actor: Adult) -> PagesForLessons:
        return await told(agreed.all(actor, profile_id))

    @router.post(OF_A_CHILD)
    async def agree(profile_id: UUID, yes: Yes, actor: Adult) -> PagesForLessons:
        """Said twice, it is the same yes."""
        if yes.recipient != recipient:
            raise ApiError(409, "page_changed")
        seen = PageSeen(yes.document_id, yes.reading_id, yes.page, yes.text)
        try:
            return await told(agreed.agree(actor, profile_id, seen))
        except NoSuchPage:
            raise ApiError(404, "no_such_page") from None
        except PageChanged:
            raise ApiError(409, "page_changed") from None
        except NoRoom:
            raise ApiError(409, "no_room") from None

    @router.delete(f"{OF_A_CHILD}/{{agreement_id}}")
    async def take_back(profile_id: UUID, agreement_id: UUID, actor: Adult) -> PagesForLessons:
        return await told(agreed.take_back(actor, profile_id, agreement_id))

    return router
