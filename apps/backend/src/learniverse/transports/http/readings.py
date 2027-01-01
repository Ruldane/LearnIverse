"""The text of one document, for the adults of the family. They ask for it, and a worker has it read."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from learniverse.kernel.access import Actor
from learniverse.modules.identity.public import SignIn
from learniverse.modules.ingest.public import Reading, Readings
from learniverse.modules.learners.public import Profiles
from learniverse.transports.http.documents import OF_A_CHILD
from learniverse.transports.http.errors import ApiError
from learniverse.transports.http.profiles import of_the_family

OF_A_DOCUMENT = f"{OF_A_CHILD}/{{document_id}}/reading"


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

    return router
