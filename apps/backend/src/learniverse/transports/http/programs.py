"""Where official texts ask for what a lesson teaches, for an adult."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends

from learniverse.kernel.language import Language
from learniverse.modules.curriculum.public import Programs, Skill, Territory
from learniverse.modules.identity.public import SignIn
from learniverse.transports.http.access import adult


def create_router(sign_in: SignIn, programs: Programs) -> APIRouter:
    router = APIRouter(prefix="/programs", tags=["curriculum"], dependencies=[Depends(adult(sign_in))])

    @router.get("/{skill}")
    async def today(skill: Skill, locale: Language) -> list[Territory]:
        return await programs.asking_for(skill, locale, datetime.now(UTC).date())

    return router
