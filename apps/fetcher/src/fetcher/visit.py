"""One address, read from stdin, in a process of its own: python -m fetcher.visit, in an empty folder."""

import json
import re
import resource
import sys
from contextlib import closing
from email.message import Message
from http.client import HTTPException, HTTPResponse
from pathlib import Path
from typing import get_args
from urllib.parse import urljoin

from fetcher.address import Address, Code, Refused, read_address
from fetcher.article import article
from fetcher.network import REAL, Ways, open_way

ANSWER = "answer"
MOST = {
    "text/html": 3_000_000,
    "application/pdf": 50_000_000,
    "image/jpeg": 15_000_000,
    "image/png": 15_000_000,
}
MOST_MOVES = 5
PIECE = 1 << 16
MOVED = (301, 302, 303, 307, 308)
SAID: dict[int, Code] = {
    404: "not_found",
    410: "not_found",
    401: "refused_by_site",
    402: "refused_by_site",
    403: "refused_by_site",
    429: "refused_by_site",
    451: "refused_by_site",
}
# No cookie, no referrer, no language, no word about who asks.
ASKED = {"User-Agent": "Learniverse", "Accept": ", ".join(MOST), "Connection": "close"}
CHARSET = re.compile(r"[a-z0-9][a-z0-9._:-]{0,39}")
# How the process ends says why it failed. Every other end is a page that broke it.
ENDS: dict[int, Code] = {10 + place: code for place, code in enumerate(get_args(Code))}


def visit(text: str, folder: Path, ways: Ways) -> None:
    address = read_address(text)
    try:
        for _ in range(MOST_MOVES + 1):
            moved = _ask(address, folder, ways)
            if moved is None:
                return
            address = moved
    except TimeoutError:
        raise Refused("too_slow") from None
    except (HTTPException, OSError, ValueError):
        raise Refused("unreachable") from None
    raise Refused("too_many_moves")


def _ask(address: Address, folder: Path, ways: Ways) -> Address | None:
    # The answer is closed too: when the site says that it closes, the connection forgets it.
    with closing(open_way(address, ways)) as connection:
        connection.request("GET", address.target, headers=ASKED | {"Host": address.host})
        with connection.getresponse() as answer:
            if answer.status in MOVED:
                return _next(address, answer.getheader("Location"))
            if answer.status != 200:
                raise Refused(SAID.get(answer.status, "unreachable"))
            _keep(address, answer, folder)
    return None


def _next(address: Address, where: str | None) -> Address:
    if not where:
        raise Refused("unreachable")
    moved = read_address(urljoin(address.text, _letters(where)))
    if (address.scheme, moved.scheme) == ("https", "http"):
        raise Refused("not_secure")
    return moved


def _letters(header: str) -> str:
    """Python reads a header as if each byte were a letter. Most sites write accents in UTF-8."""
    try:
        return header.encode("latin-1").decode("utf-8")
    except UnicodeError:
        return header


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
        visit(sys.stdin.buffer.read().decode("utf-8", "strict"), Path.cwd(), ways)
    except UnicodeDecodeError:
        sys.exit(next(end for end, code in ENDS.items() if code == "not_an_address"))
    except Refused as refusal:
        sys.exit(next(end for end, code in ENDS.items() if code == refusal.code))


if __name__ == "__main__":
    main()
