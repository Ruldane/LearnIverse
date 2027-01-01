"""What the process keeps, gives up and never says."""

import logging
import os
import socket
import time
from contextlib import suppress
from pathlib import Path
from threading import Thread

import pytest

from extractor.programs import CannotRead, run
from extractor.server import Handler
from tests.conftest import Client, serving
from tests.papers import EXERCISE, dense, page, saved, scanned

PDF = "application/pdf"
WRITTEN = [list(EXERCISE)]


def readers() -> list[str]:
    """The programs at work in this container, by name. What ended and waits to be counted is not at work."""
    found = []
    for folder in Path("/proc").glob("[0-9]*"):
        try:
            command = (folder / "cmdline").read_bytes().replace(b"\0", b" ").decode()
        except OSError:
            continue
        if any(name in command for name in ("extractor.reading", "tesseract", "pdftoppm", "pdftotext")):
            found.append(command)
    return found


def until(condition: object, seconds: float = 10) -> None:
    assert callable(condition)
    end = time.monotonic() + seconds
    while not condition():
        assert time.monotonic() < end, readers()
        time.sleep(0.02)


@pytest.fixture(scope="module")
def booklet() -> bytes:
    """More than ten seconds of work."""
    return scanned(*[dense()] * 12)


def start(client: Client, content: bytes, kind: str = PDF) -> socket.socket:
    """Ask, and do not wait for the answer."""
    until(lambda: not readers())
    until(lambda: client.ask(b"", "image/png")[0] == 422)
    connection = client.connection()
    connection.request("POST", "/read", content, {"Content-Type": kind})
    until(readers)
    assert connection.sock
    return connection.sock


def test_a_reading_that_is_too_long_stops(booklet: bytes) -> None:
    with serving(deadline_s=1.5) as client:
        began = time.monotonic()
        assert client.ask(booklet, PDF) == (422, {"code": "too_slow"})
        assert time.monotonic() - began < 4
        # A page takes more than two seconds: this is not the end of its work, it was stopped.
        until(lambda: not readers(), 0.5)
        assert client.texts(saved(page())) == WRITTEN


def test_a_reading_stops_when_nobody_waits_for_it(client: Client, booklet: bytes) -> None:
    start(client, booklet).close()
    until(lambda: not readers(), 3)
    until(lambda: client.ask(saved(page()))[0] == 200)


def test_one_at_a_time_and_the_others_are_told_at_once(client: Client, booklet: bytes) -> None:
    first = start(client, booklet)
    began = time.monotonic()
    assert client.ask(saved(page())) == (503, {"code": "busy"})
    assert client.ask(b"", method="GET", path="/health")[0] == 200
    assert time.monotonic() - began < 2
    first.close()
    until(lambda: client.ask(saved(page()))[0] == 200)


def test_the_place_is_free_before_the_answer_leaves(monkeypatch: pytest.MonkeyPatch) -> None:
    """Who has an answer may ask again at once."""
    taken = []
    send = Handler._send

    def watched(handler: Handler, status: int, said: bytes) -> None:
        taken.append(handler.server.place.locked())
        send(handler, status, said)

    monkeypatch.setattr(Handler, "_send", watched)
    with serving() as client:
        assert client.texts(saved(page())) == WRITTEN
        assert client.ask(b"")[0] == 422
    assert taken == [False, False]


def test_somebody_who_sends_slowly_does_not_keep_the_place() -> None:
    with serving(patience_s=0.5) as client:
        slow = socket.create_connection(("127.0.0.1", client.port))
        slow.sendall(
            b"POST /read HTTP/1.1\r\nHost: x\r\nContent-Type: image/png\r\nContent-Length: 999\r\n\r\nab"
        )
        time.sleep(1)
        assert client.texts(saved(page())) == WRITTEN
        slow.close()


def test_one_letter_from_time_to_time_does_not_keep_the_place() -> None:
    with serving(patience_s=0.5) as client, socket.create_connection(("127.0.0.1", client.port)) as slow:
        slow.sendall(
            b"POST /read HTTP/1.1\r\nHost: x\r\nContent-Type: image/png\r\nContent-Length: 999\r\n\r\n"
        )
        with suppress(ConnectionError):
            for _ in range(15):
                slow.sendall(b"a")
                time.sleep(0.1)
        assert client.texts(saved(page())) == WRITTEN


def test_more_text_than_the_application_takes_is_not_sent(
    client: Client, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("extractor.server.MOST_SAID", 100)
    assert client.ask(saved(page())) == (422, {"code": "unreadable"})


@pytest.mark.parametrize("signal", ["XCPU", "KILL"])
def test_a_program_that_used_all_its_time_is_said(tmp_path: Path, signal: str) -> None:
    with pytest.raises(CannotRead) as refusal:
        run(tmp_path, "sh", "-c", f"kill -{signal} $$")
    assert refusal.value.code == "too_slow"


def test_nothing_stays_after_a_reading(client: Client) -> None:
    folder = Path(os.environ.get("TMPDIR", "/tmp"))
    before = set(folder.iterdir())
    client.texts(saved(page()))
    client.ask(b"%PDF- nothing", PDF)
    assert set(folder.iterdir()) == before
    until(lambda: not readers())


def test_the_programs_receive_no_setting_of_this_process(
    client: Client, booklet: bytes, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SOMETHING_PRIVATE", "value")
    asked = start(client, booklet)
    seen = []
    for folder in Path("/proc").glob("[0-9]*"):
        try:
            command, values = (folder / "cmdline").read_bytes(), (folder / "environ").read_bytes()
        except OSError:
            continue
        if b"extractor.reading" in command or b"tesseract" in command:
            seen.append(values)
    asked.close()
    assert seen
    assert not any(b"PRIVATE" in values for values in seen)


def test_the_programs_have_limits(client: Client, booklet: bytes) -> None:
    asked = start(client, booklet)
    until(lambda: any(command.startswith("tesseract") for command in readers()))
    limits = [
        (folder / "limits").read_text()
        for folder in Path("/proc").glob("[0-9]*")
        if (folder / "cmdline").read_bytes().startswith(b"tesseract")
    ]
    asked.close()
    assert limits
    for name in ("Max address space", "Max cpu time", "Max file size", "Max core file size"):
        [line] = [line for line in limits[0].splitlines() if line.startswith(name)]
        assert "unlimited" not in line.removeprefix(name).split()[0], line


@pytest.mark.parametrize(
    ("method", "path", "kind", "status"),
    [("POST", "/read", "text/html", 415), ("POST", "/other", PDF, 404), ("GET", "/read", PDF, 404)],
)
def test_it_does_one_thing(client: Client, method: str, path: str, kind: str, status: int) -> None:
    assert client.ask(b"", kind, method, path)[0] == status


def test_a_file_that_is_too_large_is_refused_before_it_is_read(client: Client) -> None:
    with socket.create_connection(("127.0.0.1", client.port), timeout=5) as asked:
        asked.sendall(
            b"POST /read HTTP/1.1\r\nHost: x\r\nContent-Type: image/png\r\nContent-Length: 50000001\r\n\r\n"
        )
        assert b" 413 " in asked.recv(99)


def test_the_log_has_no_word_of_the_page(client: Client, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    client.texts(saved(page()))
    client.ask(b"%PDF- Martin", PDF)
    assert "image/png" in caplog.text
    assert "unreadable" in caplog.text
    assert "fractions" not in caplog.text
    assert "Martin" not in caplog.text


def test_many_at_the_same_time_leave_it_standing(client: Client) -> None:
    answers: list[int] = []
    content = saved(page())
    threads = [Thread(target=lambda: answers.append(client.ask(content)[0])) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert set(answers) <= {200, 503}
    assert 200 in answers
    assert client.texts(content) == WRITTEN
