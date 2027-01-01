"""What the process answers, refuses and never says."""

import json
import logging
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from itertools import pairwise
from threading import Event

import pytest

from encoder.model import NUMBERS, Model
from encoder.server import MOST_BYTES, MOST_LINES, MOST_PASSAGES
from tests.conftest import Client, serving

CAKE = ["Exercice 4.", "", "Léa partage un gâteau en huit parts égales.", "Combien reste-t-il de parts ?"]


class Slow:
    """Each text takes the time that the test gives it."""

    space = "slow"

    def __init__(self) -> None:
        self.began, self.go = Event(), Event()
        self.order: list[str] = []
        self.at_work = self.most_at_work = 0

    def size(self, text: str) -> int:
        return 64

    def question(self, text: str) -> list[float]:
        return self._numbers(text)

    def passage(self, text: str) -> list[float]:
        return self._numbers(text)

    def _numbers(self, text: str) -> list[float]:
        self.order.append(text)
        self.at_work += 1
        self.most_at_work = max(self.most_at_work, self.at_work)
        self.began.set()
        assert self.go.wait(20)
        time.sleep(0.02)
        self.at_work -= 1
        return [1.0]


class Broken(Slow):
    """Says what it was reading when it breaks, like some libraries do."""

    broken = True

    def _numbers(self, text: str) -> list[float]:
        if self.broken:
            raise ValueError(f"cannot read {text}")
        return [1.0]


def test_a_question(client: Client, model: Model) -> None:
    status, said = client.ask("/question", {"words": "partager une tarte"})
    assert status == 200
    assert said["space"] == model.space
    assert said["vector"] == pytest.approx(model.question("partager une tarte"), abs=1e-6)


def test_a_page(client: Client, model: Model) -> None:
    status, said = client.ask("/page", {"lines": CAKE})
    assert (status, said["space"]) == (200, model.space)
    [passage] = said["passages"]
    assert (passage["first"], passage["last"]) == (0, 3)
    text = "\n".join(line for line in CAKE if line)
    assert passage["vector"] == pytest.approx(model.passage(text), abs=1e-6)


def test_a_long_page_has_several_passages(client: Client) -> None:
    status, said = client.ask("/page", {"lines": CAKE * 10})
    assert status == 200
    places = [(passage["first"], passage["last"]) for passage in said["passages"]]
    assert len(places) > 3
    assert all(last < first for (_, last), (first, _) in pairwise(places))
    assert all(len(passage["vector"]) == NUMBERS for passage in said["passages"])


def test_an_empty_page(client: Client, model: Model) -> None:
    assert client.ask("/page", {"lines": ["", " "]}) == (200, {"space": model.space, "passages": []})


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("/question", b"{"),
        ("/question", b"\xff"),
        ("/question", []),
        ("/question", {}),
        ("/question", {"words": 4}),
        ("/question", {"words": " "}),
        ("/question", {"words": "a", "more": 1}),
        ("/page", {"lines": "a"}),
        ("/page", {"lines": [None]}),
        ("/page", {"words": "a"}),
        ("/page", {"lines": ["a"], "more": 1}),
        ("/page", b"[" * 100_000),
        ("/page", {"lines": ["a"] * (MOST_LINES + 1)}),
    ],
)
def test_what_is_badly_written_is_refused(client: Client, path: str, body: object) -> None:
    assert client.ask(path, body) == (422, {"code": "invalid"})
    assert client.ask("/health", method="GET") == (200, {})


def test_half_a_letter_does_not_stop_the_process(client: Client) -> None:
    """JSON can hold a half of a pair. No text can."""
    assert client.ask("/question", b'{"words": "\\ud83c"}') == (422, {"code": "invalid"})
    assert client.ask("/page", b'{"lines": ["\\ud83c"]}') == (422, {"code": "invalid"})


def test_what_is_too_large_is_refused_before_it_is_read(client: Client) -> None:
    for size in (str(MOST_BYTES + 1), "many", "-1", None):
        connection = client.connection()
        connection.putrequest("POST", "/page")
        if size:
            connection.putheader("Content-Length", size)
        connection.endheaders()
        answer = connection.getresponse()
        assert (answer.status, json.loads(answer.read())) == (413, {"code": "too_large"})
        connection.close()


def test_a_page_that_would_take_minutes_is_refused_before_it_is_read() -> None:
    """A page of a book has less than 30 passages."""
    slow = Slow()
    slow.go.set()
    with serving(slow) as client:
        assert client.ask("/page", {"lines": ["a"] * (MOST_PASSAGES + 1)}) == (422, {"code": "too_long"})
        assert slow.order == []
        status, said = client.ask("/page", {"lines": ["a"] * MOST_PASSAGES})
        assert (status, len(said["passages"])) == (200, MOST_PASSAGES)


def test_other_addresses(client: Client) -> None:
    assert client.ask("/other", {"words": "a"}) == (404, {"code": "unknown"})
    assert client.ask("/question", method="GET") == (404, {"code": "unknown"})


def test_a_question_passes_between_two_passages() -> None:
    slow = Slow()
    with serving(slow) as client, ThreadPoolExecutor(2) as pool:
        page = pool.submit(client.ask, "/page", {"lines": [f"line {number}" for number in range(200)]})
        assert slow.began.wait(10)
        question = pool.submit(client.ask, "/question", {"words": "a question"})
        time.sleep(0.2)
        slow.go.set()
        assert question.result(20)[0] == 200
        assert page.result(20)[0] == 200
    assert slow.order.index("a question") < 20
    assert slow.most_at_work == 1


def test_too_many_at_once_are_told_at_once() -> None:
    slow = Slow()
    with serving(slow, most_at_once=2) as client, ThreadPoolExecutor(2) as pool:
        waiting = [pool.submit(client.ask, "/question", {"words": "a"}) for _ in range(2)]
        assert slow.began.wait(10)
        _until(lambda: client.ask("/question", {"words": "b"}) == (503, {"code": "busy"}))
        began = time.monotonic()
        assert client.ask("/question", {"words": "b"}) == (503, {"code": "busy"})
        assert client.ask("/health", method="GET")[0] == 200
        assert time.monotonic() - began < 2
        slow.go.set()
        assert [one.result(20)[0] for one in waiting] == [200, 200]
        _until(lambda: client.ask("/question", {"words": "b"})[0] == 200)


def test_a_sender_that_stops_in_the_middle_frees_the_place(model: Model) -> None:
    with serving(model, most_at_once=1, patience_s=0.3) as client:
        connection = client.connection()
        connection.putrequest("POST", "/page")
        connection.putheader("Content-Length", "1000")
        connection.endheaders(b'{"lines"')
        _until(lambda: client.ask("/question", {"words": "b"})[0] == 200)
        connection.close()


def test_a_sender_that_is_too_slow_is_left(model: Model) -> None:
    """Each letter arrives in time, and the whole never would."""
    with serving(model, most_at_once=1, patience_s=0.5) as client:
        connection = client.connection()
        connection.putrequest("POST", "/page")
        connection.putheader("Content-Length", "1000")
        connection.endheaders()
        with pytest.raises(OSError):
            for _ in range(50):
                connection.send(b" ")
                time.sleep(0.1)
        connection.close()
        assert client.ask("/question", {"words": "b"})[0] == 200


def test_a_model_that_breaks_is_not_a_bad_question(caplog: pytest.LogCaptureFixture) -> None:
    broken = Broken()
    with serving(broken, most_at_once=1) as client:
        for path, body in (("/question", {"words": "a secret"}), ("/page", {"lines": ["a secret"]})):
            with pytest.raises(OSError):
                client.ask(path, body)
        broken.broken = False
        _until(lambda: client.ask("/question", {"words": "a"})[0] == 200)
    assert "ValueError" in caplog.text
    assert "secret" not in caplog.text


def test_no_word_is_written_in_the_logs(client: Client, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG):
        client.ask("/page", {"lines": ["a secret of a child"]})
        client.ask("/question", b'{"words": "a secret of a child", ')
        client.ask("/a-secret-of-a-child", {})
    assert "passages" in caplog.text
    assert "secret" not in caplog.text


def _until(condition: Callable[[], bool]) -> None:
    end = time.monotonic() + 10
    while not condition():
        assert time.monotonic() < end
        time.sleep(0.02)
