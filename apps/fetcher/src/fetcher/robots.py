"""What a site asks of programs that nobody sent: RFC 9309. Python reads these rules in another order."""

import re
from collections.abc import Iterator
from dataclasses import replace
from http.client import HTTPResponse
from string import ascii_letters, digits
from urllib.parse import quote

from fetcher.address import KEPT, Address, Refused
from fetcher.asking import ask
from fetcher.network import Ways

NAME = "learniverse"
MOST_BYTES = 500 * 1024
WHO = re.compile(r"[a-z_-]+|\*")
WRITTEN = re.compile(r"%([0-9a-fA-F]{2})")
PLAIN = ascii_letters + digits + "-._~"


def without_doubt(ways: Ways) -> Ways:
    """A name that nobody knows can be our own network that is broken. Only the site says that it is gone."""

    def resolve(host: str, port: int) -> list[str]:
        try:
            found = ways.resolve(host, port)
        except Refused:
            found = []
        if not found:
            raise Refused("unreachable")
        return found

    return replace(ways, resolve=resolve)


def check_rules(address: Address, ways: Ways) -> None:
    """Raise when robots are not welcome there, and when nobody can tell."""
    try:
        said = ask(replace(address, target="/robots.txt"), ways, _read, accept="text/plain")
    except Refused as refusal:
        if refusal.code == "not_found":
            return
        raise
    if not welcomes(said, address.target):
        raise Refused("not_for_robots")


def _read(_: Address, answer: HTTPResponse) -> str:
    if answer.getheader("Content-Encoding", "identity") != "identity":
        raise Refused("unknown_type")
    return answer.read(MOST_BYTES).decode("utf-8-sig", "replace")


def welcomes(said: str, target: str) -> bool:
    """The longest rule that fits decides, and `allow` wins between two equal ones."""
    groups = _groups(said)
    rules = groups.get(NAME, groups.get("*", []))
    path = _same_letters(target)
    fitting = [(len(rule), allow) for allow, rule in rules if rule and _fits(rule, path)]
    return max(fitting, default=(0, True))[1]


def _groups(said: str) -> dict[str, list[tuple[bool, str]]]:
    groups: dict[str, list[tuple[bool, str]]] = {}
    who: list[str] = []
    ruled = False
    for name, value in _lines(said):
        if name == "user-agent":
            # Several names in a row share what follows.
            who = [] if ruled else who
            ruled = False
            if known := WHO.match(value.lower()):
                who.append(known[0])
                groups.setdefault(known[0], [])
        elif name in ("allow", "disallow"):
            ruled = True
            for one in who:
                groups[one].append((name == "allow", _same_letters(value)))
    return groups


def _lines(said: str) -> Iterator[tuple[str, str]]:
    for line in said.splitlines():
        name, _, value = line.partition("#")[0].partition(":")
        yield name.strip().lower(), value.strip()


def _same_letters(path: str) -> str:
    """One way to write each letter. What has a meaning of its own, like `%2F`, stays apart."""

    def plain(found: re.Match[str]) -> str:
        letter = chr(int(found[1], 16))
        return letter if letter in PLAIN else found[0].upper()

    return WRITTEN.sub(plain, quote(path, safe=KEPT))


def _fits(rule: str, path: str) -> bool:
    """`*` is anything, and `$` at the end is the end. Each part is looked for once: no rule takes long."""
    ends = rule.endswith("$")
    first, *parts = rule.removesuffix("$").split("*")
    if not path.startswith(first):
        return False
    at = len(first)
    if ends:
        if not parts:
            return path == first
        last = parts.pop()
        if len(path) - len(last) < at or not path.endswith(last):
            return False
        path = path[: len(path) - len(last)]
    for part in parts:
        found = path.find(part, at)
        if found < 0:
            return False
        at = found + len(part)
    return True
