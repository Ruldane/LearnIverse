"""Follow a job while it runs. A browser that is cut comes back alone, with the last number that it saw."""

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from time import monotonic
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.sse import EventSourceResponse, ServerSentEvent

from learniverse.kernel.errors import Unavailable
from learniverse.modules.operations.public import JobEvents, JobNews
from learniverse.transports.http.access import SessionCookie, Sessions, anybody
from learniverse.transports.http.errors import NO_STORE, ApiError

PAUSE_S = 1.0
# Then the browser asks again. A reader who left without a word is forgotten.
LIFE_S = 60.0
COME_BACK_MS = 1_000
BIGGEST = 2**31 - 1


def create_router(sessions: Sessions, events: JobEvents) -> APIRouter:
    router = APIRouter(tags=["jobs"])
    find = anybody(sessions)

    async def read(job_id: UUID, session: str, seen: int) -> JobNews:
        """Who asks, and what they may see, are never remembered between two questions."""
        news = await events.since(await find(session), job_id, seen)
        if news is None:
            raise ApiError(404, "no_such_job")
        return news

    async def first(
        job_id: UUID,
        session: SessionCookie = "",
        last_event_id: Annotated[int, Header(ge=0, le=BIGGEST)] = 0,
    ) -> JobNews:
        news = await read(job_id, session, last_event_id)
        if news.finished and not news.events:
            # The only answer after which a browser stops coming back.
            raise HTTPException(204, headers=NO_STORE)
        return news

    @router.get("/jobs/{job_id}/events", response_class=EventSourceResponse)
    async def follow(
        job_id: UUID,
        news: Annotated[JobNews, Depends(first)],
        session: SessionCookie = "",
        last_event_id: Annotated[int, Header(ge=0, le=BIGGEST)] = 0,
    ) -> AsyncIterator[ServerSentEvent]:
        async for event in _told(news, last_event_id, lambda seen: read(job_id, session, seen)):
            yield event

    return router


async def _told(
    news: JobNews, seen: int, read: Callable[[int], Awaitable[JobNews]]
) -> AsyncIterator[ServerSentEvent]:
    end = monotonic() + LIFE_S
    while True:
        for event in news.events:
            yield ServerSentEvent(data=event, id=str(event.number), retry=COME_BACK_MS)
            seen = event.number
        if news.finished or monotonic() > end:
            return
        await asyncio.sleep(PAUSE_S)
        try:
            news = await read(seen)
        except ApiError:
            return
        except Unavailable:
            news = JobNews(False, ())
