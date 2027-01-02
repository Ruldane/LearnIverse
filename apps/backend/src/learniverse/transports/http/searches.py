"""The questions that an adult can let leave for a search engine, and what came back."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from learniverse.kernel.access import Actor
from learniverse.modules.identity.public import SignIn
from learniverse.modules.ingest.public import (
    Found,
    NoSuchQuestion,
    NoSuchSpace,
    Question,
    SearchClosed,
    TooManyToday,
    WebSearch,
)
from learniverse.transports.http.access import adult
from learniverse.transports.http.errors import ApiError
from learniverse.transports.http.imports import DOOR


class Questions(BaseModel):
    engine: str
    questions: list[Question]


class Asked(BaseModel):
    """A name of the list above. There is no place for words."""

    model_config = ConfigDict(extra="forbid")

    question: Annotated[str, Field(max_length=200)]


def create_router(sign_in: SignIn, search: WebSearch) -> APIRouter:
    router = APIRouter(tags=["ingest"])
    Adult = Annotated[Actor, Depends(adult(sign_in))]

    @router.get("/web/questions")
    async def questions(_: Adult) -> Questions:
        return Questions(engine=search.engine, questions=search.questions)

    @router.post(f"{DOOR}/searches")
    async def find(workspace_id: UUID, asked: Asked, actor: Adult) -> Found:
        try:
            return await search.find(actor.at(workspace_id), asked.question)
        except NoSuchQuestion:
            raise ApiError(404, "no_such_question") from None
        except NoSuchSpace:
            raise ApiError(404, "no_such_space") from None
        except SearchClosed:
            raise ApiError(409, "search_closed") from None
        except TooManyToday:
            raise ApiError(409, "too_many_today") from None

    return router
