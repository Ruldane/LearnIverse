"""What can be kept, how much of it, and why the rest is refused."""

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from learniverse.modules.ingest.domain.pictures import Picture, jpeg, png
from learniverse.modules.ingest.domain.refusals import Refused

# The words of a web page come from an address only: nobody sends them.
Kind = Literal["image/jpeg", "image/png", "application/pdf", "text/plain"]
SENT: tuple[Kind, ...] = ("image/jpeg", "image/png", "application/pdf")

LARGEST: Mapping[Kind, int] = {
    "image/jpeg": 15_000_000,
    "image/png": 15_000_000,
    "application/pdf": 50_000_000,
    "text/plain": 1_000_000,
}
MOST_POINTS = 64_000_000
FAMILY_BYTES, FAMILY_DOCUMENTS = 300_000_000, 200

SIGNATURES: Mapping[Kind, bytes] = {
    "text/plain": b"",
    "image/jpeg": b"\xff\xd8",
    "image/png": b"\x89PNG\r\n\x1a\n",
    "application/pdf": b"%PDF-",
}


@dataclass(frozen=True)
class Examined:
    """Ready to be kept. The size in points is known for a picture only."""

    kind: Kind
    content: bytes
    digest: str
    width: int | None = None
    height: int | None = None


@dataclass(frozen=True)
class Document:
    id: UUID
    kind: Kind
    size: int
    width: int | None
    height: int | None
    added_at: datetime


class NoRoom(Exception):
    """The family has reached what it can keep."""


def examine(kind: Kind, content: bytes) -> Examined:
    """Raise `Refused` when the content is not what the sender says, is broken, or opens into too much."""
    if not content.startswith(SIGNATURES[kind]):
        raise Refused("not_that_type")
    if kind == "text/plain":
        if not _is_text(content):
            raise Refused("not_that_type")
        return Examined(kind, content, _digest(content))
    if kind == "application/pdf":
        # What is inside is read later, in a process that has nothing to lose.
        if b"%%EOF" not in content[-1024:]:
            raise Refused("unreadable")
        return Examined(kind, content, _digest(content))
    picture: Picture = jpeg(content) if kind == "image/jpeg" else png(content)
    if picture.width * picture.height > MOST_POINTS:
        raise Refused("too_many_points")
    return Examined(kind, picture.content, _digest(picture.content), picture.width, picture.height)


def _is_text(content: bytes) -> bool:
    """Lines that a person sees as they are: a mark that hides or turns letters is not one of them."""
    try:
        text = content.decode()
    except UnicodeDecodeError:
        return False
    lines = text.split("\n")
    clean = all(line and line.isprintable() and line == line.strip() for line in lines)
    return clean and any(letter.isalnum() for letter in text)


def _digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()
