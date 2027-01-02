"""Official sources: what was read, when, and what may be done with it. An unknown right is a refusal."""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from typing import Literal, get_args

type Permission = Literal["allowed", "refused", "unknown"]
type State = Literal[
    "not_read", "out_of_date", "not_in_force_yet", "unreviewed", "to_review_again", "reviewed"
]
# Not `type`: it would become a reference in the schema of a route, or hide its values from `get_args`.
Use = Literal["fetch", "store", "index", "send_cloud", "quote", "adapt", "redistribute"]
USES: tuple[Use, ...] = get_args(Use)
Found = Literal["same", "changed", "gone"]

ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
TERRITORY = re.compile(r"[A-Z]{2}(-[A-Z0-9]{1,3})?")
LANGUAGE = re.compile(r"[a-z]{2}")
SHA256 = re.compile(r"[0-9a-f]{64}")


class BadRegistry(Exception):
    """The registry says more than it can prove. The message names the entry."""


@dataclass(frozen=True)
class Rights:
    uses: dict[Use, Permission]
    licence: str | None
    # The page that says what is allowed, and the day when it was read.
    stated_at: str | None
    read_on: date | None


@dataclass(frozen=True)
class Review:
    """A named and qualified person compared the source with what we say of it. Never an agent."""

    by: str
    on: date
    until: date


@dataclass(frozen=True)
class Source:
    """One edition. A new edition is another source, so that past work still names what it followed."""

    id: str
    authority: str
    # ISO 3166. Where the text applies, never where a family comes from.
    jurisdiction: str
    languages: list[str]
    kind: Literal["program", "guidance"]
    title: str
    url: str
    edition: str | None
    published_on: date | None
    applies_from: date | None
    applies_until: date | None
    read_on: date | None
    sha256: str | None
    depends_on: list[str]
    replaced_by: str | None
    rights: Rights
    review: Review | None


@dataclass(frozen=True)
class Look:
    """The last time that the site answered. No digest: it said that the page is gone."""

    on: date
    sha256: str | None


@dataclass(frozen=True)
class SinceRead:
    """What a robot found on a later day. It compares, and understands nothing of what is written."""

    found: Found
    on: date


def to_watch(source: Source) -> bool:
    """A digest means that somebody opened it. Who refused one program is not asked by another one."""
    return source.sha256 is not None and source.rights.uses["fetch"] != "refused" and not source.replaced_by


def since_read(source: Source, look: Look | None) -> SinceRead | None:
    """None when nothing is known: nobody looked, or somebody read it again after that look."""
    if look is None or source.read_on is None or source.sha256 is None or look.on <= source.read_on:
        return None
    if look.sha256 is None:
        return SinceRead("gone", look.on)
    return SinceRead("same" if look.sha256 == source.sha256 else "changed", look.on)


def state(source: Source, day: date) -> State:
    if source.read_on is None:
        return "not_read"
    if source.replaced_by or (source.applies_until and source.applies_until < day):
        return "out_of_date"
    if source.applies_from and source.applies_from > day:
        return "not_in_force_yet"
    if source.review is None:
        return "unreviewed"
    return "reviewed" if day <= source.review.until else "to_review_again"


def allowed(source: Source) -> list[Use]:
    return [use for use in USES if source.rights.uses[use] == "allowed"]


def check(sources: Sequence[Source]) -> None:
    """Raises `BadRegistry` for the first entry that breaks a rule."""
    known = {source.id for source in sources}
    if len(known) < len(sources):
        twice = [source.id for source in sources]
        raise BadRegistry(f"used twice: {next(id for id in twice if twice.count(id) > 1)}")
    for source in sources:
        for problem, found in {**_form(source), **_proof(source), **_links(source, known)}.items():
            if found:
                raise BadRegistry(f"{source.id}: {problem}")


def _form(source: Source) -> dict[str, bool]:
    addresses = [source.url, source.rights.stated_at or source.url]
    return {
        "the id is not lower case words and hyphens": not ID.fullmatch(source.id),
        "the territory is not an ISO 3166 code": not TERRITORY.fullmatch(source.jurisdiction),
        "no language, or not a code of two letters": not source.languages
        or not all(LANGUAGE.fullmatch(one) for one in source.languages),
        "an address is not https": not all(one.startswith("https://") for one in addresses),
        "the digest is not a SHA-256": source.sha256 is not None and not SHA256.fullmatch(source.sha256),
        "it ends before it starts": bool(
            source.applies_from and source.applies_until and source.applies_until < source.applies_from
        ),
    }


def _proof(source: Source) -> dict[str, bool]:
    rights, review = source.rights, source.review
    learned = [source.published_on, source.applies_from, source.applies_until, source.sha256, review]
    return {
        "it was not read, and something is said of it": source.read_on is None and any(learned),
        "a right is missing": set(rights.uses) != set(USES),
        "a right is allowed, and no page that was read says it": "allowed" in rights.uses.values()
        and not (rights.stated_at and rights.read_on),
        "the review has no name": review is not None and not review.by.strip(),
        "the review ends before it starts": review is not None and review.until < review.on,
        "the review is older than the reading": bool(
            review and source.read_on and review.on < source.read_on
        ),
    }


def _links(source: Source, known: set[str]) -> dict[str, bool]:
    others = known - {source.id}
    return {
        "what replaces it is not in the registry": source.replaced_by is not None
        and source.replaced_by not in others,
        "what it depends on is not in the registry": not others.issuperset(source.depends_on),
    }
