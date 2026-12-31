"""Sign-in, sign-out and "who am I". The browser gets two cookies and no token."""

import logging
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import APIRouter, Cookie, Request
from fastapi.responses import RedirectResponse

from learniverse.kernel.errors import Unavailable
from learniverse.modules.identity.public import Refused, SignIn
from learniverse.transports.http.errors import NO_STORE, ApiError

SESSION, ATTEMPT = "learniverse_session", "learniverse_sign_in"
# Narrow paths: the sign-in service shares our address and must not receive our session.
SESSION_PATH, ATTEMPT_PATH = "/api/v1", "/api/v1/auth"
ATTEMPT_LIFE_S = 600
LANGUAGES = ("en", "fr")

SessionCookie = Annotated[str, Cookie(alias=SESSION)]
AttemptCookie = Annotated[str, Cookie(alias=ATTEMPT)]
log = logging.getLogger(__name__)


def create_router(sign_in: SignIn, public_url: str) -> APIRouter:
    router = APIRouter(tags=["identity"])
    _add_attempt(router, sign_in, public_url)
    _add_session(router, sign_in)
    return router


def _add_attempt(router: APIRouter, sign_in: SignIn, public_url: str) -> None:
    address = urlsplit(public_url)

    def keep(response: RedirectResponse, name: str, value: str, path: str, life: int | None) -> None:
        secure = address.scheme == "https"
        response.set_cookie(name, value, life, path=path, secure=secure, httponly=True, samesite="lax")

    @router.get("/auth/login")
    async def login(request: Request, lang: str = "") -> RedirectResponse:
        language = _known(lang)
        if request.headers.get("host") != address.netloc:
            # Opened as `localhost` for example: the cookie would not come back. Start at the right address.
            return _go(f"{public_url}/api/v1/auth/login?lang={language}")
        try:
            url, secret = await sign_in.start(language)
        except Unavailable as error:
            return _home(language, "unavailable", error)
        response = _go(url)
        keep(response, ATTEMPT, f"{language}.{secret}", ATTEMPT_PATH, ATTEMPT_LIFE_S)
        return response

    @router.get("/auth/callback")
    async def callback(
        state: str = "", code: str = "", attempt: AttemptCookie = "", previous: SessionCookie = ""
    ) -> RedirectResponse:
        lang, _, secret = attempt.partition(".")
        language = _known(lang)
        try:
            token = await sign_in.finish(secret, state, code, previous)
        except Refused as error:
            response = _home(language, "failed", error)
        except Unavailable as error:
            response = _home(language, "unavailable", error)
        else:
            response = _home(language)
            # Ends with the browser. The server ends it earlier, whatever the browser says.
            keep(response, SESSION, token, SESSION_PATH, None)
        response.delete_cookie(ATTEMPT, ATTEMPT_PATH)
        return response


def _add_session(router: APIRouter, sign_in: SignIn) -> None:
    @router.post("/auth/logout")
    async def logout(lang: str = "", session: SessionCookie = "") -> RedirectResponse:
        language = _known(lang)
        try:
            url = await sign_in.sign_out(session, language)
            response = _go(url) if url else _home(language)
        except Unavailable as error:
            response = _home(language, "sign_out_incomplete", error)
        response.delete_cookie(SESSION, SESSION_PATH)
        return response

    @router.get("/auth/session")
    async def session_state(session: SessionCookie = "") -> dict[str, bool]:
        """For the page: being signed out is not an error."""
        return {"signed_in": await sign_in.user_of(session) is not None}

    @router.get("/me")
    async def me(session: SessionCookie = "") -> dict[str, str]:
        user_id = await sign_in.user_of(session)
        if user_id is None:
            raise ApiError(401, "not_signed_in")
        return {"id": str(user_id)}


def _known(language: str) -> str:
    return language if language in LANGUAGES else LANGUAGES[0]


def _go(url: str) -> RedirectResponse:
    return RedirectResponse(url, 303, NO_STORE)


def _home(language: str, problem: str = "", why: Exception | None = None) -> RedirectResponse:
    if problem:
        log.warning("sign-in %s: %s", problem, why)
    return _go(f"/?lang={language}{f'&sign_in={problem}' if problem else ''}")
