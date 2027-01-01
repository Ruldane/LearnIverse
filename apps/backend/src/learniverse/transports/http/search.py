"""Find a page of one child by its words or by its meaning, for the adults of the family."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from learniverse.kernel.access import Actor
from learniverse.modules.identity.public import SignIn
from learniverse.modules.ingest.public import one_line
from learniverse.modules.learners.public import Profiles
from learniverse.modules.retrieval.public import MOST_LETTERS, Answer, Finder, NoWords
from learniverse.transports.http.documents import OF_A_CHILD
from learniverse.transports.http.errors import ApiError
from learniverse.transports.http.profiles import of_the_family


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # In the body: an address is written in logs and in the history of the browser.
    words: Annotated[str, Field(max_length=MOST_LETTERS), AfterValidator(one_line)]


def create_router(sign_in: SignIn, profiles: Profiles, finder: Finder) -> APIRouter:
    router = APIRouter(tags=["retrieval"])
    Adult = Annotated[Actor, Depends(of_the_family(sign_in, profiles))]

    @router.post(f"{OF_A_CHILD}/search")
    async def pages(profile_id: UUID, question: Question, actor: Adult) -> Answer:
        """Nothing is changed, and nothing of the question is kept."""
        try:
            return await finder.find(actor, profile_id, question.words)
        except NoWords:
            raise ApiError(422, "no_words") from None

    return router
