"""The text of one document, for the adults of the family. They ask for it, and a worker has it read."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Response
from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from learniverse.kernel.access import Actor
from learniverse.modules.identity.public import SignIn
from learniverse.modules.ingest.public import (
    MOST_LETTERS,
    MOST_LINES,
    MOST_PAGES,
    Correction,
    LineChanged,
    NoSuchLine,
    Place,
    Reading,
    Readings,
    one_line,
)
from learniverse.modules.learners.public import Profiles
from learniverse.transports.http.documents import OF_A_CHILD
from learniverse.transports.http.errors import NO_STORE, ApiError
from learniverse.transports.http.profiles import of_the_family

OF_A_DOCUMENT = f"{OF_A_CHILD}/{{document_id}}/reading"
PageNumber = Annotated[int, Path(ge=0, lt=MOST_PAGES)]


class Written(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # The version that the person was reading, null when nobody had corrected the line.
    after: UUID | None
    # Null when the line is left out.
    text: Annotated[str, Field(max_length=MOST_LETTERS), AfterValidator(one_line)] | None


def create_router(sign_in: SignIn, profiles: Profiles, readings: Readings) -> APIRouter:
    router = APIRouter(tags=["ingest"])
    Adult = Annotated[Actor, Depends(of_the_family(sign_in, profiles))]

    @router.get(OF_A_DOCUMENT)
    async def last(profile_id: UUID, document_id: UUID, actor: Adult) -> Reading:
        reading = await readings.last(actor, profile_id, document_id)
        if reading is None:
            raise ApiError(404, "no_reading")
        return reading

    @router.post(OF_A_DOCUMENT, status_code=202)
    async def ask(profile_id: UUID, document_id: UUID, actor: Adult) -> Reading:
        """The same one when it is asked twice. A new one after a failure."""
        reading = await readings.ask(actor, profile_id, document_id)
        if reading is None:
            raise ApiError(404, "no_such_document")
        return reading

    @router.get(f"{OF_A_DOCUMENT}/{{reading_id}}/pages/{{page}}/picture")
    async def picture(
        profile_id: UUID, document_id: UUID, reading_id: UUID, page: PageNumber, actor: Adult
    ) -> Response:
        found = await readings.picture(actor, profile_id, document_id, reading_id, page)
        if found is None:
            raise ApiError(404, "no_picture")
        return Response(found, media_type="image/jpeg", headers=NO_STORE)

    @router.put(f"{OF_A_DOCUMENT}/{{reading_id}}/lines/{{page}}/{{line}}")
    async def correct(
        profile_id: UUID,
        document_id: UUID,
        reading_id: UUID,
        page: PageNumber,
        line: Annotated[int, Path(ge=0, lt=MOST_LINES)],
        written: Written,
        actor: Adult,
    ) -> Correction:
        place = Place(profile_id, document_id, reading_id, page, line)
        try:
            return await readings.correct(actor, place, written.text, written.after)
        except LineChanged:
            raise ApiError(409, "line_changed") from None
        except NoSuchLine:
            raise ApiError(404, "no_such_line") from None

    return router
