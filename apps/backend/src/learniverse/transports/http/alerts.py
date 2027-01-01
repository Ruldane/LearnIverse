"""The alerts of children, for the owner of the application. Anybody else learns only that it is not them."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from learniverse.kernel.access import Actor
from learniverse.modules.identity.public import SignIn
from learniverse.modules.safeguarding.public import AlertBook, RaisedAlert
from learniverse.transports.http.access import adult
from learniverse.transports.http.errors import ApiError


class Alerts(BaseModel):
    owner: bool
    # Of who asks: the command that names the owner needs it.
    account: UUID
    alerts: list[RaisedAlert]


def create_router(sign_in: SignIn, book: AlertBook) -> APIRouter:
    router = APIRouter(tags=["safeguarding"])
    Adult = Annotated[Actor, Depends(adult(sign_in))]

    @router.get("/alerts")
    async def read(actor: Adult) -> Alerts:
        alerts = await book.read(actor)
        return Alerts(owner=alerts is not None, account=actor.user_id, alerts=alerts or [])

    @router.post("/alerts/{alert_id}/read", status_code=204)
    async def mark(alert_id: UUID, actor: Adult) -> None:
        """Again changes nothing: the first day stays."""
        if not await book.mark(actor, alert_id):
            raise ApiError(404, "no_alert")

    return router
