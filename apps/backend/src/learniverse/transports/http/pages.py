"""Answers for a browser that follows a link or sends a form: redirects, one word on a problem, cookies."""

import logging
from urllib.parse import urlsplit

from fastapi.responses import RedirectResponse

from learniverse.transports.http.errors import NO_STORE

SESSION = "learniverse_session"
# A narrow path: the sign-in service shares our address and must not receive our session.
SESSION_PATH = "/api/v1"
LANGUAGES = ("en", "fr")
log = logging.getLogger(__name__)


def known(language: str) -> str:
    return language if language in LANGUAGES else LANGUAGES[0]


def go(url: str) -> RedirectResponse:
    return RedirectResponse(url, 303, NO_STORE)


def home(
    language: str, subject: str = "", problem: str = "", why: Exception | None = None
) -> RedirectResponse:
    if problem:
        log.warning("%s %s: %s", subject, problem, why)
    return go(f"/?lang={language}{f'&{subject}={problem}' if problem else ''}")


def keep(
    response: RedirectResponse, public_url: str, name: str, value: str, path: str, life: int | None
) -> None:
    secure = urlsplit(public_url).scheme == "https"
    response.set_cookie(name, value, life, path=path, secure=secure, httponly=True, samesite="lax")


def keep_session(response: RedirectResponse, public_url: str, token: str) -> None:
    """Ends with the browser. The server ends it earlier, whatever the browser says."""
    keep(response, public_url, SESSION, token, SESSION_PATH, None)
