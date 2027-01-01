"""The end of the wire where the mail account is. It sends one kind of letter, to one address."""

import logging
from datetime import datetime
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, ValidationError
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route

from learniverse.kernel.errors import Unavailable
from learniverse.modules.safeguarding.public import Alert, Postbox

MOST_BYTES = 1_000
log = logging.getLogger(__name__)


class Notice(BaseModel):
    """Whoever reaches this process can send a time and a reference, and no word of their own."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: UUID
    raised_at: AwareDatetime
    tries: int


def create_app(postbox: Postbox) -> Starlette:
    async def post(request: Request) -> Response:
        content = bytearray()
        async for piece in request.stream():
            content += piece
            if len(content) > MOST_BYTES:
                return Response(status_code=422)
        try:
            notice = Notice.model_validate_json(bytes(content))
        except ValidationError:
            return Response(status_code=422)
        raised_at: datetime = notice.raised_at
        try:
            await postbox.post(Alert(notice.id, raised_at, notice.tries))
        except Unavailable as problem:
            log.error("alert %s: %s", notice.id, problem)
            return Response(status_code=503)
        return Response(status_code=204)

    async def health(_: Request) -> Response:
        return Response(status_code=204)

    return Starlette(routes=[Route("/alert", post, methods=["POST"]), Route("/health", health)])
