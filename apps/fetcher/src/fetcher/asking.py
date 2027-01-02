"""One question to a site, and where it sends us next. Each address on the way is checked like the first."""

from collections.abc import Callable
from contextlib import closing
from http.client import HTTPResponse
from urllib.parse import urljoin

from fetcher.address import Address, Code, Refused, read_address
from fetcher.network import Ways, open_way

MOST = {
    "text/html": 3_000_000,
    "application/pdf": 50_000_000,
    "image/jpeg": 15_000_000,
    "image/png": 15_000_000,
}
MOST_MOVES = 5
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
ASKED = {"User-Agent": "Learniverse", "Connection": "close"}


def ask[T](
    address: Address,
    ways: Ways,
    take: Callable[[Address, HTTPResponse], T],
    may_ask: Callable[[Address], None] = lambda _: None,
    accept: str = ", ".join(MOST),
) -> T:
    """`may_ask` refuses an address before anything is sent there."""
    for _ in range(MOST_MOVES + 1):
        may_ask(address)
        # The answer is closed too: when the site says that it closes, the connection forgets it.
        with closing(open_way(address, ways)) as connection:
            headers = ASKED | {"Host": address.host, "Accept": accept}
            connection.request("GET", address.target, headers=headers)
            with connection.getresponse() as answer:
                if answer.status not in MOVED:
                    if answer.status != 200:
                        raise Refused(SAID.get(answer.status, "unreachable"))
                    return take(address, answer)
                address = _next(address, answer.getheader("Location"))
    raise Refused("too_many_moves")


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
