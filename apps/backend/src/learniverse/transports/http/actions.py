"""Every action of the catalog, for our own page."""

from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends

from learniverse.actions.dispatcher import ActionRefused, Caller, Dispatcher
from learniverse.kernel.access import Actor
from learniverse.modules.identity.public import SignIn
from learniverse.transports.http.access import anybody
from learniverse.transports.http.errors import ApiError

# What the browser of a family can do. A new right is a decision, so it is not taken from the catalog.
SESSION_SCOPES = frozenset(
    {
        "alert:raise",
        "lesson:read",
        "practice:use",
        "profile:read",
        "teacher:read",
        "teacher:write",
        "trouble:report",
        "view:read",
        "view:write",
        "world:read",
        "world:write",
    }
)
STATUS = {"unknown_action": 404, "missing_scope": 403, "invalid_input": 422}


def create_router(sign_in: SignIn, dispatcher: Dispatcher) -> APIRouter:
    router = APIRouter(tags=["actions"])
    Person = Annotated[Actor, Depends(anybody(sign_in))]

    @router.post("/actions/{name}")
    async def invoke(
        name: str, arguments: Annotated[dict[str, Any], Body()], actor: Person
    ) -> dict[str, Any]:
        try:
            result = await dispatcher.invoke(Caller(actor, SESSION_SCOPES, "http"), name, arguments)
        except ActionRefused as refused:
            raise ApiError(STATUS.get(refused.code, 409), refused.code, refused.field_errors) from None
        return result.model_dump(mode="json")

    return router
