"""Probes. `live` is about the process itself, `ready` about what it needs to serve a request."""

from collections.abc import Awaitable, Callable

from fastapi import APIRouter, Response

Probe = Callable[[], Awaitable[bool]]


def create_router(is_ready: Probe) -> APIRouter:
    router = APIRouter(prefix="/health", tags=["health"])

    @router.get("/live")
    async def live() -> dict[str, str]:
        return {"status": "ok"}

    @router.get("/ready")
    async def ready(response: Response) -> dict[str, str]:
        if await is_ready():
            return {"status": "ok"}
        response.status_code = 503
        return {"status": "unavailable"}

    return router
