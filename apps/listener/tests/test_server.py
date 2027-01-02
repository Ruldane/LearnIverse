"""What the process answers, refuses and never says."""

import json
import logging
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from listener.lines import Line
from listener.server import MOST_BYTES as MOST
from listener.words import Heard
from tests.conftest import Client, serving, sound

MOST_BYTES = MOST["/answer"]
GOOD = "/answer?language=en&first=3&second=6"


class Slow:
    """It answers when the test says so."""

    def __init__(self) -> None:
        self.began, self.go = Event(), Event()
        self.heard: list[tuple[bytes, int, int]] = []

    def hear(self, sound: bytes, first: int, second: int) -> Heard:
        self.heard.append((sound, first, second))
        self.began.set()
        assert self.go.wait(20)
        return "first"

    def hear_line(self, sound: bytes, lines: Sequence[str]) -> Line:
        raise AssertionError

    def knows(self, line: str) -> bool:
        raise AssertionError


class Broken(Slow):
    def hear(self, sound: bytes, first: int, second: int) -> Heard:
        raise RuntimeError("a secret of a child")


@pytest.mark.parametrize(
    ("path", "name", "heard"),
    [
        (GOOD, "en-third", "first"),
        ("/answer?language=fr&first=6&second=3", "fr-tiers", "second"),
        (GOOD, "en-unsure", "unsure"),
        (GOOD, "en-game", "nothing"),
    ],
)
def test_it_gives_one_of_four_answers_and_nothing_else(
    client: Client, path: str, name: str, heard: str
) -> None:
    assert client.ask(path, sound(name)) == (200, {"heard": heard})


def test_each_language_has_its_ear() -> None:
    english, french = Slow(), Slow()
    english.go.set()
    french.go.set()
    with serving({"en": english, "fr": french}) as client:
        client.ask("/answer?second=3&language=fr&first=12", b"ab")
    assert (english.heard, french.heard) == ([], [(b"ab", 12, 3)])


@pytest.mark.parametrize(
    "asked",
    [
        "",
        "language=en",
        "language=en&first=3",
        "language=es&first=3&second=6",
        "language=en&first=1&second=6",
        "language=en&first=3&second=13",
        "language=en&first=3&second=3",
        "language=en&first=three&second=6",
        "language=en&first=3&second=6&second=4",
        "language=en&first=3&second=6&words=yes",
        "language=en&first=+3&second=6",
        "language=en&first=%33%33&second=6",
        "language=en&first=%C2%B3&second=6",
    ],
)
def test_what_is_badly_asked_is_refused(client: Client, asked: str) -> None:
    assert client.ask(f"/answer?{asked}", b"ab") == (422, {"code": "invalid"})


@pytest.mark.parametrize("body", [b"", b"abc"])
def test_what_is_not_a_sound_is_refused(client: Client, body: bytes) -> None:
    assert client.ask(GOOD, body) == (422, {"code": "invalid"})


def test_noise_is_not_an_answer_and_breaks_nothing(client: Client) -> None:
    for body in (b"\xff\x7f" * 20_000, bytes(range(256)) * 200, b"\x00\x80"):
        assert client.ask(GOOD, body) == (200, {"heard": "nothing"})
    assert client.ask(GOOD, sound("en-third")) == (200, {"heard": "first"})


def test_the_longest_sound_fits_and_one_more_does_not(client: Client) -> None:
    assert client.ask(GOOD, sound("en-third").ljust(MOST_BYTES, b"\0")) == (200, {"heard": "first"})
    for size in (str(MOST_BYTES + 1), "many", "-1", None):
        connection = client.connection()
        connection.putrequest("POST", GOOD)
        if size:
            connection.putheader("Content-Length", size)
        connection.endheaders()
        answer = connection.getresponse()
        assert (answer.status, json.loads(answer.read())) == (413, {"code": "too_large"})
        connection.close()


def test_other_addresses(client: Client) -> None:
    assert client.ask("/other", b"ab") == (404, {"code": "unknown"})
    assert client.ask(GOOD, method="GET") == (404, {"code": "unknown"})
    assert client.ask("/health", method="GET") == (200, {})


def test_too_many_at_once_are_told_at_once() -> None:
    slow = Slow()
    with serving({"en": slow}, most_at_once=2) as client, ThreadPoolExecutor(2) as pool:
        waiting = [pool.submit(client.ask, GOOD, b"ab") for _ in range(2)]
        _until(lambda: len(slow.heard) == 2)
        began = time.monotonic()
        assert client.ask(GOOD, b"ab") == (503, {"code": "busy"})
        assert client.ask("/health", method="GET")[0] == 200
        assert time.monotonic() - began < 2
        slow.go.set()
        assert [one.result(20)[0] for one in waiting] == [200, 200]
        _until(lambda: client.ask(GOOD, b"ab")[0] == 200)


@pytest.mark.parametrize("starts", [b"ab", b""])
def test_a_sender_that_stops_in_the_middle_frees_the_place(starts: bytes) -> None:
    slow = Slow()
    slow.go.set()
    with serving({"en": slow}, most_at_once=1, patience_s=0.3) as client:
        connection = client.connection()
        connection.putrequest("POST", GOOD)
        connection.putheader("Content-Length", "1000")
        connection.endheaders(starts)
        _until(lambda: client.ask(GOOD, b"ab")[0] == 200)
        connection.close()


def test_a_sender_that_is_too_slow_is_left() -> None:
    """Each piece arrives in time, and the whole never would."""
    slow = Slow()
    slow.go.set()
    with serving({"en": slow}, most_at_once=1, patience_s=0.5) as client:
        connection = client.connection()
        connection.putrequest("POST", GOOD)
        connection.putheader("Content-Length", "1000")
        connection.endheaders()
        with pytest.raises(OSError):
            for _ in range(50):
                connection.send(b"a")
                time.sleep(0.1)
        connection.close()
        assert client.ask(GOOD, b"ab")[0] == 200


def test_a_model_that_breaks_frees_the_place_and_says_no_word(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG), serving({"en": Broken()}, most_at_once=1) as client:
        for _ in range(2):
            with pytest.raises(OSError):
                client.ask(GOOD, b"ab")
    assert "RuntimeError" in caplog.text
    assert "secret" not in caplog.text


def test_no_word_of_a_child_is_written_anywhere() -> None:
    """In another process, where everything that the library writes is seen too."""
    program = """
import logging, sys
from tests.conftest import serving, sound
from listener.server import settle
ears = settle()
with serving(ears) as client:
    for name in ("en-third", "en-unsure", "en-game"):
        client.ask("/answer?language=en&first=3&second=6", sound(name))
    client.ask("/answer?language=en&first=3&second=6&said=third", b"ab")
"""
    done = subprocess.run([sys.executable, "-c", program], capture_output=True, text=True, check=True)
    told = (done.stdout + done.stderr).lower()
    assert "en, 0.9 s of sound" in told
    for word in ("third", "know", "game", "first", "second", "unsure", "nothing"):
        assert word not in told


def _until(condition: Callable[[], bool]) -> None:
    end = time.monotonic() + 10
    while not condition():
        assert time.monotonic() < end
        time.sleep(0.02)
