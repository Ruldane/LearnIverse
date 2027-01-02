"""The documents of one child, for the adults of the family."""

from collections.abc import Mapping
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response

from learniverse.kernel.access import Actor
from learniverse.modules.identity.public import SignIn
from learniverse.modules.ingest.public import (
    LARGEST,
    SENT,
    Document,
    Kind,
    NoRoom,
    Reason,
    Refused,
    Shelf,
    receive,
)
from learniverse.modules.learners.public import Profiles
from learniverse.transports.http.errors import NO_STORE, ApiError
from learniverse.transports.http.profiles import PLACE, of_the_family
from learniverse.transports.http.reception import Reception

OF_A_CHILD = f"{PLACE}/{{profile_id}}/documents"
ENDINGS: Mapping[Kind, str] = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "application/pdf": "pdf",
    "text/plain": "txt",
}
STATUS: Mapping[Reason, int] = {"not_that_type": 415, "unreadable": 422, "too_many_points": 413}


def create_router(sign_in: SignIn, profiles: Profiles, shelf: Shelf) -> APIRouter:
    router = APIRouter(tags=["ingest"])
    reception = Reception()
    Adult = Annotated[Actor, Depends(of_the_family(sign_in, profiles))]

    @router.get(OF_A_CHILD)
    async def of_a_child(profile_id: UUID, actor: Adult) -> list[Document]:
        return await shelf.of(actor, profile_id)

    @router.post(OF_A_CHILD, status_code=201)
    async def add(profile_id: UUID, request: Request, actor: Adult) -> Document:
        """The body is the file itself. The right was checked before its first byte is read."""
        kind = _kind(request)
        if int(request.headers.get("content-length", 0)) > LARGEST[kind]:
            raise ApiError(413, "too_large")
        async with reception.place(actor.user_id):
            content = await reception.read(request.stream(), LARGEST[kind])
            try:
                return await receive(shelf, actor, profile_id, kind, content)
            except Refused as refused:
                raise ApiError(STATUS[refused.code], refused.code) from None
            except NoRoom:
                raise ApiError(409, "no_room") from None

    @router.get(f"{OF_A_CHILD}/{{document_id}}/content")
    async def content(profile_id: UUID, document_id: UUID, actor: Adult) -> Response:
        """To download, never to open: a browser runs what is inside some files."""
        found = await shelf.content(actor, profile_id, document_id)
        if found is None:
            raise ApiError(404, "no_such_document")
        kind, kept = found
        name = f"learniverse-{document_id}.{ENDINGS[kind]}"
        headers = {**NO_STORE, "Content-Disposition": f'attachment; filename="{name}"'}
        return Response(kept, media_type=kind, headers=headers)

    @router.delete(f"{OF_A_CHILD}/{{document_id}}", status_code=204)
    async def erase(profile_id: UUID, document_id: UUID, actor: Adult) -> None:
        await shelf.erase(actor, profile_id, document_id)

    return router


def _kind(request: Request) -> Kind:
    said = request.headers.get("content-type", "").partition(";")[0].strip().lower()
    for kind in SENT:
        if said == kind:
            return kind
    raise ApiError(415, "unknown_type")
