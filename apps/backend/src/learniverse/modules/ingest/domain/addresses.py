"""An address of the web that an adult gives, and the door of the family that lets it leave."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from urllib.parse import urlsplit
from uuid import UUID

from learniverse.modules.ingest.domain.readings import State

# What the family lets leave: nothing, the addresses that an adult gives, or these and searches too.
Opens = Literal["closed", "given", "searched"]
# The words of the fetcher, then ours: an installation without a way out.
Unopened = Literal[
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
    "web_not_set_up",
]
LONGEST_ADDRESS = 2000
# For a family. An adult gives a few, and nobody uses this house to ask the same site all day.
MOST_A_DAY = 50


@dataclass(frozen=True)
class WebChange:
    opens: Opens
    # False for another adult of the family, and for somebody who left.
    by_me: bool
    at: datetime


@dataclass(frozen=True)
class Door:
    opens: Opens
    # The newest first.
    changes: list[WebChange]


@dataclass(frozen=True)
class Import:
    """An address that somebody asked for, and the document that came. `opened_address` is who answered."""

    id: UUID
    address: str
    asked_at: datetime
    state: State
    failure: str | None
    document_id: UUID | None
    opened_address: str | None
    opened_at: datetime | None


@dataclass(frozen=True)
class Fetched:
    """What a site sent, and only the words of a web page. `address` is who answered, after every move."""

    address: str
    kind: str
    content: bytes


class CannotOpen(Exception):
    """Trying again at once would not help."""

    def __init__(self, code: Unopened) -> None:
        super().__init__(code)
        self.code: Unopened = code


class WebClosed(Exception):
    """The family lets nothing leave."""


class TooManyToday(Exception):
    """The family gave as many addresses, or asked for as many searches, as it can in a day."""


def given_address(typed: str) -> str:
    """What an adult typed, without what is never sent. Raise `ValueError` when it is not an address."""
    address = typed.strip().partition("#")[0]
    refused = ValueError("not an address")
    if len(address) > LONGEST_ADDRESS or not address.isprintable():
        raise refused
    try:
        parts = urlsplit(address)
    except ValueError:
        raise refused from None
    # A password is never kept, so an address with one is not taken at all.
    if parts.scheme not in ("http", "https") or not parts.hostname or "@" in parts.netloc:
        raise refused
    return address
