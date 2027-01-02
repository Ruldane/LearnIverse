"""A browser that talks to the real API, and a person who knows the right password."""

from fastapi.testclient import TestClient
from sqlalchemy.engine import URL

from learniverse.adapters.oidc.settings import OidcSettings
from learniverse.entrypoints.api import Voices, build
from learniverse.modules.exports.public import Renderer
from learniverse.modules.ingest.public import Engine
from learniverse.modules.media.public import Listener, Speaker
from learniverse.modules.retrieval.public import Encoder
from tests.fakes.encoder import FakeEncoder
from tests.fakes.engine import FakeEngine
from tests.fakes.listener import FakeListener
from tests.fakes.oidc import CLIENT_ID, CLIENT_SECRET, INTERNAL, ISSUER, PUBLIC, FakeProvider
from tests.fakes.renderer import FakeRenderer
from tests.fakes.speaker import FakeSpeaker

LOGIN, CALLBACK = "/api/v1/auth/login", "/api/v1/auth/callback"
LOGOUT, SESSION, ME = "/api/v1/auth/logout", "/api/v1/auth/session", "/api/v1/me"


def visit(
    database: URL,
    provider: FakeProvider,
    address: str = PUBLIC,
    renderer: Renderer | None = None,
    encoder: Encoder | None = None,
    recipient: str = "fixture",
    engine: Engine | None = None,
    speaker: Speaker | None = None,
    listener: Listener | None = None,
) -> TestClient:
    settings = OidcSettings(address, ISSUER, INTERNAL, CLIENT_ID, CLIENT_SECRET)
    printer, meaning = renderer or FakeRenderer(), encoder or FakeEncoder()
    voices = Voices(speaker or FakeSpeaker(), listener or FakeListener())
    app = build(
        database, settings, printer, meaning, voices, recipient, engine or FakeEngine(), provider.transport
    )
    return TestClient(app, address, follow_redirects=False)


def sign_in(browser: TestClient, provider: FakeProvider, subject: str = "subject-1") -> str:
    """Return the address where the person lands."""
    answer = provider.approve(browser.get(LOGIN).headers["location"], subject)
    return browser.get(CALLBACK, params=answer).headers["location"]
