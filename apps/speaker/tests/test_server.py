"""What the process answers, refuses and never says."""

import io
import json
import logging
import time
import wave
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from tests.conftest import Client, serving

from speaker.server import MOST_BYTES
from speaker.voice import Silent
from speaker.words import MOST_LETTERS

GOOD = {"text": "One third.", "language": "en"}


class Slow:
    """It speaks when the test says so."""

    def __init__(self) -> None:
        self.began, self.go = Event(), Event()
        self.said: list[str] = []

    def say(self, text: str) -> bytes:
        self.said.append(text)
        self.began.set()
        assert self.go.wait(20)
        return b"sound"


class Broken(Slow):
    def say(self, text: str) -> bytes:
        raise Silent


class Worse(Slow):
    def say(self, text: str) -> bytes:
        raise RuntimeError(f"cannot say {text}")


@pytest.mark.parametrize("language", ["en", "fr"])
def test_it_says_a_text(client: Client, language: str) -> None:
    status, kind, said = client.ask("/speech", {"text": "Un tiers, one third.", "language": language})
    assert (status, kind) == (200, "audio/wav")
    with wave.open(io.BytesIO(said)) as sound:
        assert 1 < sound.getnframes() / sound.getframerate() < 5


def test_each_language_has_its_voice_and_receives_plain_words() -> None:
    english, french = Slow(), Slow()
    english.go.set()
    french.go.set()
    with serving({"en": english, "fr": french}) as client:
        assert client.ask("/speech", {"text": "Une\npart", "language": "fr"}) == (200, "audio/wav", b"sound")
    assert (english.said, french.said) == ([], ["Une part"])


@pytest.mark.parametrize(
    "body",
    [
        b"{",
        b"\xff",
        b"[" * 7_000,
        [],
        {},
        {"text": "a"},
        {"language": "en"},
        {**GOOD, "language": "es"},
        {**GOOD, "language": ["en"]},
        {**GOOD, "text": ""},
        {**GOOD, "text": "a" * (MOST_LETTERS + 1)},
        {**GOOD, "voice": "/etc/passwd"},
        b'{"text": "\\ud83c", "language": "en"}',
    ],
)
def test_what_is_badly_written_is_refused(client: Client, body: object) -> None:
    assert client.code("/speech", body) == (422, "invalid")
    assert client.code("/health", method="GET") == (200, None)


def test_the_longest_text_fits(client: Client) -> None:
    """A letter of four bytes stays four bytes, and a sender may write it with twelve."""
    slow = Slow()
    slow.go.set()
    with serving({"en": slow}) as short:
        text = "\U0001d4b6" * MOST_LETTERS
        assert short.ask("/speech", {"text": text, "language": "en"})[0] == 200
    assert slow.said == [text]


def test_what_is_too_large_is_refused_before_it_is_read(client: Client) -> None:
    for size in (str(MOST_BYTES + 1), "many", "-1", None):
        connection = client.connection()
        connection.putrequest("POST", "/speech")
        if size:
            connection.putheader("Content-Length", size)
        connection.endheaders()
        answer = connection.getresponse()
        assert (answer.status, json.loads(answer.read())) == (413, {"code": "too_large"})
        connection.close()


def test_other_addresses(client: Client) -> None:
    assert client.code("/other", GOOD) == (404, "unknown")
    assert client.code("/speech", method="GET") == (404, "unknown")


def test_too_many_at_once_are_told_at_once() -> None:
    slow = Slow()
    with serving({"en": slow}, most_at_once=2) as client, ThreadPoolExecutor(2) as pool:
        waiting = [pool.submit(client.ask, "/speech", GOOD) for _ in range(2)]
        assert slow.began.wait(10)
        _until(lambda: client.ask("/speech", GOOD)[0] == 503)
        began = time.monotonic()
        assert client.code("/speech", GOOD) == (503, "busy")
        assert client.code("/health", method="GET") == (200, None)
        assert time.monotonic() - began < 2
        slow.go.set()
        assert [one.result(20)[0] for one in waiting] == [200, 200]
        _until(lambda: client.ask("/speech", GOOD)[0] == 200)


def test_a_voice_that_says_nothing_is_told() -> None:
    with serving({"en": Broken()}, most_at_once=1) as client:
        for _ in range(2):
            assert client.code("/speech", GOOD) == (503, "silent")


@pytest.mark.parametrize("starts", [b'{"text"', b""])
def test_a_sender_that_stops_in_the_middle_frees_the_place(starts: bytes) -> None:
    slow = Slow()
    slow.go.set()
    with serving({"en": slow}, most_at_once=1, patience_s=0.3) as client:
        connection = client.connection()
        connection.putrequest("POST", "/speech")
        connection.putheader("Content-Length", "1000")
        connection.endheaders(starts)
        _until(lambda: client.ask("/speech", GOOD)[0] == 200)
        connection.close()


def test_a_sender_that_is_too_slow_is_left() -> None:
    """Each letter arrives in time, and the whole never would."""
    slow = Slow()
    slow.go.set()
    with serving({"en": slow}, most_at_once=1, patience_s=0.5) as client:
        connection = client.connection()
        connection.putrequest("POST", "/speech")
        connection.putheader("Content-Length", "1000")
        connection.endheaders()
        with pytest.raises(OSError):
            for _ in range(50):
                connection.send(b" ")
                time.sleep(0.1)
        connection.close()
        assert client.ask("/speech", GOOD)[0] == 200


def test_no_word_is_written_in_the_logs(client: Client, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG):
        client.ask("/speech", {"text": "a secret of a child", "language": "en"})
        client.ask("/speech", b'{"text": "a secret of a child", ')
        client.ask("/a-secret-of-a-child", {})
        with serving({"en": Worse()}) as worse, pytest.raises(OSError):
            worse.ask("/speech", {"text": "a secret of a child", "language": "en"})
    assert "en, 19 letters" in caplog.text
    assert "RuntimeError" in caplog.text
    assert "secret" not in caplog.text


def _until(condition: Callable[[], bool]) -> None:
    end = time.monotonic() + 10
    while not condition():
        assert time.monotonic() < end
        time.sleep(0.02)
