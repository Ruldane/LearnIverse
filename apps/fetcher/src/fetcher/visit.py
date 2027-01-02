"""One address, read from stdin, in a process of its own: python -m fetcher.visit, in an empty folder."""

import json
import re
import resource
import sys
from email.message import Message
from http.client import HTTPException, HTTPResponse
from pathlib import Path
from typing import get_args

from fetcher.address import Address, Code, Refused, read_address
from fetcher.article import article
from fetcher.asking import MOST, ask
from fetcher.network import REAL, Ways
from fetcher.robots import check_rules, without_doubt

ANSWER = "answer"
AS_ROBOT = "--as-robot"
PIECE = 1 << 16
CHARSET = re.compile(r"[a-z0-9][a-z0-9._:-]{0,39}")
# How the process ends says why it failed. Every other end is a page that broke it.
ENDS: dict[int, Code] = {10 + place: code for place, code in enumerate(get_args(Code))}


def visit(text: str, folder: Path, ways: Ways, *, as_robot: bool = False) -> None:
    """A robot is a visit that no person asked for: it obeys the rules that the site writes for it."""
    address = read_address(text)
    if as_robot:
        ways = without_doubt(ways)
    try:
        ask(
            address,
            ways,
            lambda found, answer: _keep(found, answer, folder),
            lambda next_one: check_rules(next_one, ways) if as_robot else None,
        )
    except TimeoutError:
        raise Refused("too_slow") from None
    except (HTTPException, OSError, ValueError):
        raise Refused("unreachable") from None


def _keep(address: Address, answer: HTTPResponse, folder: Path) -> None:
    kind, charset = _type(answer.getheader("Content-Type", ""))
    # A small file can become an immense one when it is opened: we ask for none, and take none.
    if kind not in MOST or answer.getheader("Content-Encoding", "identity") != "identity":
        raise Refused("unknown_type")
    most = MOST[kind]
    if (answer.length or 0) > most:
        raise Refused("too_large")
    size = 0
    with (folder / ANSWER).open("wb") as kept:
        kept.write(_first(address, kind))
        while piece := answer.read(PIECE):
            size += len(piece)
            if size > most:
                raise Refused("too_large")
            kept.write(piece)
    if answer.length:
        raise Refused("unreachable")
    if kind == "text/html":
        _only_words(address, folder / ANSWER, charset)


def _only_words(address: Address, answer: Path, charset: str | None) -> None:
    """The page itself goes no further than this process. See ADR 0059."""
    _, _, page = answer.read_bytes().partition(b"\n")
    answer.write_bytes(_first(address, "text/plain") + article(page, charset).encode())


def _first(address: Address, kind: str) -> bytes:
    return json.dumps({"address": address.text, "kind": kind}).encode() + b"\n"


def _type(said: str) -> tuple[str, str | None]:
    message = Message()
    message["Content-Type"] = said
    charset = str(message.get_param("charset", "")).lower()
    return message.get_content_type(), charset if CHARSET.fullmatch(charset) else None


def _accept_limits() -> None:
    """For this process. Nobody can raise them again."""
    for what, most in (
        (resource.RLIMIT_AS, 1_000_000_000),
        (resource.RLIMIT_CPU, 60),
        (resource.RLIMIT_FSIZE, 60_000_000),
        (resource.RLIMIT_CORE, 0),
    ):
        resource.setrlimit(what, (most, most))


def main(ways: Ways = REAL) -> None:
    _accept_limits()
    try:
        address = sys.stdin.buffer.read().decode("utf-8", "strict")
        visit(address, Path.cwd(), ways, as_robot=AS_ROBOT in sys.argv)
    except UnicodeDecodeError:
        sys.exit(next(end for end, code in ENDS.items() if code == "not_an_address"))
    except Refused as refusal:
        sys.exit(next(end for end, code in ENDS.items() if code == refusal.code))


if __name__ == "__main__":
    main()
