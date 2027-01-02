"""What is an address of the web, read from what a person or a site wrote. Nobody is asked here."""

import re
from dataclasses import dataclass
from typing import Literal
from urllib.parse import quote, urlsplit

Code = Literal[
    "not_an_address",
    "not_public",
    "not_found",
    "not_secure",
    "refused_by_site",
    "too_many_moves",
    "unknown_type",
    "too_large",
    "too_slow",
    "unreachable",
    "no_text",
    "not_for_robots",
]
PORTS = {"http": 80, "https": 443}
LONGEST = 2000
# At least two parts, and the last one starts with a letter: no number is a name, in any of its forms.
NAME = re.compile(r"(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]([a-z0-9-]{0,61}[a-z0-9])?")
# What an address holds as it is. `%` stays: what was written for the site is not written twice.
KEPT = "%/:@!$&'()*+,;=-._~?"


class Refused(Exception):
    """The code is all that is said: a message could hold the address."""

    def __init__(self, code: Code) -> None:
        super().__init__(code)
        self.code: Code = code


@dataclass(frozen=True)
class Address:
    scheme: str
    host: str
    # The path and what follows `?`, as they are sent.
    target: str

    @property
    def port(self) -> int:
        return PORTS[self.scheme]

    @property
    def text(self) -> str:
        return f"{self.scheme}://{self.host}{self.target}"


def read_address(text: str) -> Address:
    text = text.strip(" \r\n")
    if len(text) > LONGEST or any(not sign.isprintable() for sign in text):
        raise Refused("not_an_address")
    try:
        parts = urlsplit(text)
        host = (parts.hostname or "").encode("idna").decode().removesuffix(".").lower()
        port = parts.port
    except ValueError:
        raise Refused("not_an_address") from None
    usual = PORTS.get(parts.scheme)
    if usual is None or port not in (None, usual) or "@" in parts.netloc or not NAME.fullmatch(host):
        raise Refused("not_an_address")
    target = quote(parts.path or "/", safe=KEPT)
    if parts.query:
        target += "?" + quote(parts.query, safe=KEPT)
    address = Address(parts.scheme, host, target)
    if len(address.text) > LONGEST:
        raise Refused("not_an_address")
    return address
