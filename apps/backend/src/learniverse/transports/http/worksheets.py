"""A worksheet for whoever is signed in, and its answer key for an adult only."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends

from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.identity.public import SignIn
from learniverse.modules.lessons.public import AnswerKey, Worksheet, Worksheets
from learniverse.transports.http.access import adult, anybody

type Name = Literal["unit_fractions"]


def create_router(sign_in: SignIn, worksheets: Worksheets) -> APIRouter:
    router = APIRouter(prefix="/worksheets", tags=["lessons"])

    @router.get("/{name}")
    async def to_print(
        name: Name, locale: Language, _: Annotated[Actor, Depends(anybody(sign_in))]
    ) -> Worksheet:
        return worksheets.worksheet(locale)

    @router.get("/{name}/answers")
    async def answer_key(
        name: Name, locale: Language, _: Annotated[Actor, Depends(adult(sign_in))]
    ) -> AnswerKey:
        return worksheets.answers(locale)

    return router
