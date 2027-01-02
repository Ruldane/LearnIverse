"""One child in a family space, known by a nickname only."""

import unicodedata
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Literal, get_args
from uuid import UUID

ALIAS_LENGTH = 30

# Closed lists: a text about a child cannot enter, and each choice can be obeyed by a program.
type Subject = Literal["mathematics", "reading", "foreign_language", "science"]
type Pace = Literal["rebuild", "steady", "accelerate"]
type FirstHelp = Literal["question", "example", "picture"]
type Minutes = Literal[10, 15, 20, 30]
# The places where the same lesson is done. What differs is drawn by the page.
type World = Literal["mat", "harbour", "workshop"]
type Letters = Literal["usual", "large", "largest"]
type Speed = Literal["slow", "usual", "quick"]
# What an adult allows with the microphone. Trying it: the sound stays in the page, see ADR 0071.
# Answering: it also leaves the page, to become one of four answers. See ADR 0072.
type Allows = Literal["nothing", "trying", "answering"]

# An adult does not know, or did not find it. Every other answer is the code of a grade of `curriculum`.
WITHOUT_GRADE = ("unknown", "not_listed")


class InvalidAlias(Exception):
    """This nickname is empty, too long, or cannot be shown as it was written."""


class AliasTaken(Exception):
    """Two children with the same nickname could not be told apart."""


class NoSuchSpace(Exception):
    """This person cannot add a profile there. Never say whether the space exists."""


class BriefChanged(Exception):
    """Somebody wrote or erased these answers since they were read."""


class ProgramChanged(Exception):
    """Somebody wrote or erased this answer since it was read."""


@dataclass(frozen=True)
class Profile:
    id: UUID
    alias: str


@dataclass(frozen=True)
class Brief:
    """What an adult says about how a child learns one subject. For adults: it can sound like a label."""

    subject: Subject
    pace: Pace
    first_help: FirstHelp
    minutes: Minutes
    # The last day it is used, in UTC. None: until an adult changes it.
    until: date | None
    paused: bool


@dataclass(frozen=True)
class FormerBrief:
    """Answers that others replaced. An adult can put them back."""

    pace: Pace
    first_help: FirstHelp
    minutes: Minutes
    replaced_on: date


@dataclass(frozen=True)
class SavedBrief(Brief):
    version: UUID
    # Not on pause, and its last day is not over.
    counts: bool
    # The last one first, five at most.
    before: list[FormerBrief]

    @property
    def written_on(self) -> date:
        """In UTC. A version is a UUID of version 7, so its first 48 bits are the moment of the change."""
        return datetime.fromtimestamp((self.version.int >> 80) / 1000, UTC).date()


@dataclass(frozen=True)
class FollowedProgram:
    """`follows` is the code of a grade, or one of `WITHOUT_GRADE`. A grade is true for one school year."""

    subject: Subject
    follows: str
    said_on: date
    version: UUID


@dataclass(frozen=True)
class View:
    """How a child sees a lesson, and hears it. Before a choice, it is as usual."""

    letters: Letters = "usual"
    one_at_a_time: bool = False
    speed: Speed = "usual"


@dataclass(frozen=True)
class ViewWish:
    """Without a speed, the chosen one stays: a page that was open before an update does not know it."""

    letters: Letters
    one_at_a_time: bool
    speed: Speed | None = None


def known_world(name: str | None) -> World | None:
    """A place that was removed from the list counts as no choice."""
    return next((world for world in get_args(World.__value__) if world == name), None)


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


@dataclass(frozen=True)
class MicrophoneChoice:
    """Who made the last choice, for an adult: themselves, or another adult."""

    by_me: bool
    at: datetime


@dataclass(frozen=True)
class Microphone:
    profile_id: UUID
    allows: Allows
    last: MicrophoneChoice | None
