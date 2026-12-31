"""Sign-in and sign-out. The browser gets two cookies and no token."""

from typing import Annotated
from urllib.parse import urlsplit

from fastapi import APIRouter, Cookie, Request
from fastapi.responses import RedirectResponse

from learniverse.kernel.errors import Unavailable
from learniverse.modules.identity.public import Refused, SignIn
from learniverse.transports.http.access import SessionCookie
from learniverse.transports.http.pages import SESSION, SESSION_PATH, go, home, keep, keep_session, known

ATTEMPT, ATTEMPT_PATH = "learniverse_sign_in", "/api/v1/auth"
ATTEMPT_LIFE_S = 600

AttemptCookie = Annotated[str, Cookie(alias=ATTEMPT)]


def create_router(sign_in: SignIn, public_url: str) -> APIRouter:
    router = APIRouter(tags=["identity"])
    _add_attempt(router, sign_in, public_url)
    _add_session(router, sign_in)
    return router


def _add_attempt(router: APIRouter, sign_in: SignIn, public_url: str) -> None:
    host = urlsplit(public_url).netloc

    @router.get("/auth/login")
    async def login(request: Request, lang: str = "") -> RedirectResponse:
        language = known(lang)
        if request.headers.get("host") != host:
            # Opened as `localhost` for example: the cookie would not come back. Start at the right address.
            return go(f"{public_url}/api/v1/auth/login?lang={language}")
        try:
            url, secret = await sign_in.start(language)
        except Unavailable as error:
            return home(language, "sign_in", "unavailable", error)
        response = go(url)
        keep(response, public_url, ATTEMPT, f"{language}.{secret}", ATTEMPT_PATH, ATTEMPT_LIFE_S)
        return response

    @router.get("/auth/callback")
    async def callback(
        state: str = "", code: str = "", attempt: AttemptCookie = "", previous: SessionCookie = ""
    ) -> RedirectResponse:
        lang, _, secret = attempt.partition(".")
        language = known(lang)
        try:
            token = await sign_in.finish(secret, state, code, previous)
        except Refused as error:
            response = home(language, "sign_in", "failed", error)
        except Unavailable as error:
            response = home(language, "sign_in", "unavailable", error)
        else:
            response = home(language)
            keep_session(response, public_url, token)
        response.delete_cookie(ATTEMPT, ATTEMPT_PATH)
        return response


def _add_session(router: APIRouter, sign_in: SignIn) -> None:
    @router.post("/auth/logout")
    async def logout(lang: str = "", session: SessionCookie = "") -> RedirectResponse:
        language = known(lang)
        try:
            url = await sign_in.sign_out(session, language)
            response = go(url) if url else home(language)
        except Unavailable as error:
            response = home(language, "sign_in", "sign_out_incomplete", error)
        response.delete_cookie(SESSION, SESSION_PATH)
        return response

    @router.get("/auth/session")
    async def session_state(session: SessionCookie = "") -> dict[str, bool]:
        """For the page: being signed out is not an error."""
        return {"signed_in": await sign_in.actor_of(session) is not None}
