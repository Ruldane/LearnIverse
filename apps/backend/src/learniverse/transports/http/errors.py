"""The common shape of an error, and the proof that a request comes from our own page."""

import logging
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import asdict
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from learniverse.actions.dispatcher import FieldError
from learniverse.kernel.errors import Unavailable

NO_STORE = {"Cache-Control": "no-store"}
log = logging.getLogger(__name__)


class ApiError(Exception):
    def __init__(self, status: int, code: str, fields: Sequence[FieldError] = ()) -> None:
        super().__init__(code)
        self.status = status
        self.code = code
        self.fields = fields


def install(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def refused(_: Request, error: ApiError) -> JSONResponse:
        return _answer(error.status, error.code, retryable=False, fields=error.fields)

    @app.exception_handler(RequestValidationError)
    async def malformed(_: Request, __: RequestValidationError) -> JSONResponse:
        """The default answer would send back what was received."""
        return _answer(422, "invalid_request", retryable=False)

    @app.exception_handler(Unavailable)
    async def unavailable(_: Request, error: Unavailable) -> JSONResponse:
        log.warning("unavailable: %s", error)
        return _answer(503, "unavailable", retryable=True)


def _answer(status: int, code: str, *, retryable: bool, fields: Sequence[FieldError] = ()) -> JSONResponse:
    trace_id = uuid4().hex
    log.info("answered %s %s, trace %s", status, code, trace_id)
    body = {
        "code": code,
        "message_key": f"errors.{code}",
        "retryable": retryable,
        "trace_id": trace_id,
        "field_errors": [asdict(field) for field in fields],
    }
    return JSONResponse(body, status, NO_STORE)


def business_rules(public_url: str) -> Callable[[Request, Response], Awaitable[None]]:
    """For every business route: nothing is stored by a cache, and only our own page can change something.

    A browser always says where a changing request comes from, and a page cannot lie about it.
    """

    async def check(request: Request, response: Response) -> None:
        response.headers.update(NO_STORE)
        if request.method not in ("GET", "HEAD") and request.headers.get("origin") != public_url:
            raise ApiError(403, "foreign_origin")

    return check
