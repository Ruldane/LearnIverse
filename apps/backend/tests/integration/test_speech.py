"""Who can have a passage read aloud by our own voice, and what is refused."""

import logging

import pytest
from fastapi.testclient import TestClient

from tests.fakes.oidc import FakeProvider
from tests.fakes.speaker import FakeSpeaker
from tests.fakes.visitor import sign_in
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

SPEECH = "/api/v1/speech"
ASKED = {"text": "Un tiers de la première bande.", "language": "fr"}


def test_an_adult_and_a_child_hear_a_passage(
    browser: TestClient, provider: FakeProvider, speaker: FakeSpeaker
) -> None:
    sign_in(browser, provider)
    family = open_family(browser)
    for reader in ("adult", "child"):
        if reader == "child":
            enter(browser, family, add(browser, family, "Leo"))
        heard = browser.post(SPEECH, json=ASKED, headers=SAME_ORIGIN)
        assert (heard.status_code, heard.content) == (200, b"RIFFfr")
        assert heard.headers["content-type"] == "audio/wav"
        assert heard.headers["cache-control"] == "no-store"
    assert speaker.received == [(ASKED["text"], "fr")] * 2


def test_nobody_else_makes_it_speak(
    browser: TestClient, provider: FakeProvider, speaker: FakeSpeaker
) -> None:
    unknown = browser.post(SPEECH, json=ASKED, headers=SAME_ORIGIN)
    assert (unknown.status_code, unknown.json()["code"]) == (401, "not_signed_in")
    sign_in(browser, provider)
    for origin in ({}, {"Origin": "http://elsewhere.example"}):
        foreign = browser.post(SPEECH, json=ASKED, headers=origin)
        assert (foreign.status_code, foreign.json()["code"]) == (403, "foreign_origin")
    # In an address, the words would be written in logs and in the history of the browser.
    assert browser.get(SPEECH, params=ASKED).status_code == 405
    assert speaker.received == []


@pytest.mark.parametrize(
    "wrong",
    [{"text": ""}, {"text": "a" * 601}, {"text": 4}, {"language": "es"}, {"language": None}, {"voice": "x"}],
)
def test_what_is_badly_asked_is_refused(
    browser: TestClient, provider: FakeProvider, speaker: FakeSpeaker, wrong: dict[str, object]
) -> None:
    sign_in(browser, provider)
    refused = browser.post(SPEECH, json={**ASKED, **wrong}, headers=SAME_ORIGIN)
    assert (refused.status_code, refused.json()["code"]) == (422, "invalid_request")
    assert speaker.received == []


def test_a_stopped_voice_is_told_and_no_word_is_written(
    browser: TestClient, provider: FakeProvider, speaker: FakeSpeaker, caplog: pytest.LogCaptureFixture
) -> None:
    sign_in(browser, provider)
    speaker.stopped = True
    with caplog.at_level(logging.DEBUG):
        silent = browser.post(SPEECH, json=ASKED, headers=SAME_ORIGIN)
    assert (silent.status_code, silent.json()["code"]) == (503, "unavailable")
    assert silent.json()["retryable"] is True
    assert "tiers" not in caplog.text + silent.text
