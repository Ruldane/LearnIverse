"""The real server on a free port. It opens nothing itself, and its log says nothing of what was asked."""

import hashlib
import http.client
import json
import logging
import socket
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from threading import Thread
from typing import Any

import pytest

from fetcher.server import Server, from_environment
from fetcher.trial import trial

INVENTED = (sys.executable, "-m", "tests.invented")


class Client:
    def __init__(self, port: int) -> None:
        self.port = port

    def ask(self, address: str | bytes, method: str = "POST", path: str = "/open") -> tuple[int, bytes]:
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            connection.request(method, path, address.encode() if isinstance(address, str) else address)
            answer = connection.getresponse()
            return answer.status, answer.read()
        finally:
            connection.close()

    def code(self, address: str | bytes, path: str = "/open") -> tuple[int, str]:
        status, said = self.ask(address, path=path)
        return status, json.loads(said)["code"]


@contextmanager
def serving(*, way_out: bool = True, **more: Any) -> Iterator[Client]:
    server = Server(("127.0.0.1", 0), way_out=way_out, **{"program": INVENTED, **more})
    thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
    thread.start()
    try:
        yield Client(server.server_address[1])
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def working() -> bool:
    return any(
        b"tests.invented" in (folder / "cmdline").read_bytes()
        for folder in Path("/proc").glob("[0-9]*")
        if (folder / "cmdline").exists()
    )


def test_a_page_comes_back_after_one_line(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    with serving() as client:
        status, said = client.ask("https://school.example/")
        first, _, content = said.partition(b"\n")
        assert (status, content) == (200, b"Hello")
        assert json.loads(first) == {
            "address": "https://school.example/",
            "kind": "text/plain",
        }
        assert client.code("https://school.example/gone") == (422, "not_found")
        assert client.code("https://inside.example/private") == (422, "not_public")
        assert client.code("http://postgres:5432/") == (422, "not_an_address")
        assert client.code(b"\xff\xfe") == (422, "not_an_address")
        assert client.code(b"a" * 9000) == (422, "not_an_address")
    assert "not_public" in caplog.text
    for word in ("school", "inside", "private", "postgres", "Hello"):
        assert word not in caplog.text


def test_a_look_gives_a_digest_and_never_the_page() -> None:
    with serving() as client:
        status, said = client.ask("https://school.example/", path="/look")
        assert (status, json.loads(said)) == (200, {"sha256": hashlib.sha256(b"Hello").hexdigest()})
        assert client.code("https://school.example/gone", "/look") == (422, "not_found")
        # Its rules keep robots away from there. Who was sent by a person may go.
        assert client.code("https://school.example/people", "/look") == (422, "not_for_robots")
        assert client.ask("https://school.example/people")[0] == 200


def test_a_closed_door_starts_nothing(tmp_path: Path) -> None:
    mark = tmp_path / "started"
    program = (sys.executable, "-c", f"open({str(mark)!r}, 'w')")
    with serving(way_out=False, program=program) as client:
        assert client.code("https://school.example/") == (403, "closed")
        assert client.code("https://school.example/", "/look") == (403, "closed")
        assert client.ask(b"", "GET", "/health")[0] == 200
    assert not mark.exists()


@pytest.mark.parametrize(
    ("said", "open_"), [({}, False), ({"WAY_OUT": "closed"}, False), ({"WAY_OUT": "open"}, True)]
)
def test_the_door_is_closed_unless_somebody_says_open(said: dict[str, str], open_: bool) -> None:
    assert from_environment(said) is open_


@pytest.mark.parametrize("said", ["", "true", "OPEN", "opened"])
def test_a_word_that_is_not_known_stops_the_start(said: str) -> None:
    with pytest.raises(SystemExit):
        from_environment({"WAY_OUT": said})


def test_a_site_that_drips_is_stopped_and_the_place_is_free() -> None:
    with serving(deadline_s=2.0) as client:
        began = time.monotonic()
        assert client.code("https://school.example/slow") == (422, "too_slow")
        assert time.monotonic() - began < 4
        assert not working()
        assert client.ask("https://school.example/")[0] == 200


def test_one_at_a_time_and_the_others_are_told_at_once() -> None:
    with serving(deadline_s=3.0) as client:
        slow = Thread(target=client.ask, args=("https://school.example/slow",))
        slow.start()
        time.sleep(1)
        assert client.code("https://school.example/") == (503, "busy")
        slow.join()


@pytest.mark.parametrize("end", ["import os; os._exit(99)", "raise SystemExit", "import os; os.abort()"])
def test_a_program_that_breaks_gives_nothing(end: str) -> None:
    with serving(program=(sys.executable, "-c", end)) as client:
        assert client.code("https://school.example/") == (422, "unreachable")


def test_the_program_receives_no_setting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SOMETHING_PRIVATE", "value")
    monkeypatch.setenv("HTTPS_PROXY", "http://127.0.0.1:1")
    said = "import os; open('answer', 'w').write(' '.join(sorted(os.environ)))"
    with serving(program=(sys.executable, "-c", said)) as client:
        names = set(client.ask("https://school.example/")[1].decode().split())
    assert names <= {"PATH", "PYTHONPATH", "LANG", "LC_CTYPE", "HOME", "TMPDIR"}


@pytest.mark.parametrize(
    ("method", "path"), [("POST", "/other"), ("GET", "/open"), ("GET", "/look"), ("PUT", "/open")]
)
def test_it_does_two_things(method: str, path: str) -> None:
    with serving() as client:
        assert client.ask(b"", method, path)[0] in (404, 501)


def test_somebody_who_sends_slowly_does_not_keep_the_place() -> None:
    with serving() as client, socket.create_connection(("127.0.0.1", client.port)) as slow:
        slow.sendall(b"POST /open HTTP/1.1\r\nHost: x\r\nContent-Length: 99\r\n\r\nhttps")
        time.sleep(0.5)
        assert client.ask("https://school.example/")[0] == 200


def test_it_can_be_tried_by_hand(capsys: pytest.CaptureFixture[str]) -> None:
    with serving() as client:
        assert trial("https://school.example/", client.port) == 0
        assert capsys.readouterr().out == "opened: https://school.example/, text/plain, 5 bytes\n"
        assert trial("https://school.example/", client.port, "/look") == 0
        assert capsys.readouterr().out == f"seen: {hashlib.sha256(b'Hello').hexdigest()}\n"
        assert trial("https://inside.example/", client.port) == 1
        assert capsys.readouterr().out == "not opened: not_public\n"
    with serving(way_out=False) as client:
        assert trial("https://school.example/", client.port) == 1
        assert capsys.readouterr().out == "not opened: closed\n"


@pytest.mark.parametrize("size", ["8001", "x", "-1"])
def test_a_size_that_is_not_one_is_refused_before_it_is_read(size: str) -> None:
    with serving() as client, socket.create_connection(("127.0.0.1", client.port), timeout=5) as asked:
        asked.sendall(f"POST /open HTTP/1.1\r\nHost: x\r\nContent-Length: {size}\r\n\r\n".encode())
        assert b" 422 " in asked.recv(99)


def test_the_program_has_limits() -> None:
    said = (
        "from pathlib import Path\nfrom fetcher.visit import main\n"
        "try: main()\nexcept SystemExit: Path('answer').write_bytes(Path('/proc/self/limits').read_bytes())"
    )
    with serving(program=(sys.executable, "-c", said)) as client:
        limits = client.ask("nothing")[1].decode().splitlines()
    for name in ("Max address space", "Max cpu time", "Max file size", "Max core file size"):
        [line] = [line for line in limits if line.startswith(name)]
        assert line.removeprefix(name).split()[0] != "unlimited", line
