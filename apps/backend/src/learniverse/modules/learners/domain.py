"""One child in a family space, known by a nickname only."""

import unicodedata
from dataclasses import dataclass
from uuid import UUID

ALIAS_LENGTH = 30


class InvalidAlias(Exception):
    """This nickname is empty, too long, or cannot be shown as it was written."""


class AliasTaken(Exception):
    """Two children with the same nickname could not be told apart."""


class NoSuchSpace(Exception):
    """This person cannot add a profile there. Never say whether the space exists."""


@dataclass(frozen=True)
class Profile:
    id: UUID
    alias: str


def clean_alias(text: str) -> str:
    """Accept every writing system. Refuse what hides, breaks a line or turns the text around."""
    alias = unicodedata.normalize("NFC", text).strip()
    broken = any(unicodedata.category(sign) in ("Cc", "Cs", "Zl", "Zp") for sign in alias)
    # The joiners of emoji and of Persian share the category of these signs, so directions are named.
    turned = any(unicodedata.bidirectional(sign) in DIRECTIONS for sign in alias)
    visible = any(unicodedata.category(sign)[0] in "LNPS" for sign in alias)
    if broken or turned or not visible or len(alias) > ALIAS_LENGTH:
        raise InvalidAlias
    return alias


DIRECTIONS = ("LRE", "RLE", "LRO", "RLO", "PDF", "LRI", "RLI", "FSI", "PDI")
