"""Which official sources were read, for an adult."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends

from learniverse.modules.identity.public import SignIn
from learniverse.modules.sources.public import SourceOnADay, Sources
from learniverse.transports.http.access import adult


def create_router(sign_in: SignIn, sources: Sources) -> APIRouter:
    router = APIRouter(prefix="/sources", tags=["sources"], dependencies=[Depends(adult(sign_in))])

    @router.get("")
    async def today() -> list[SourceOnADay]:
        return await sources.on(datetime.now(UTC).date())

    return router
