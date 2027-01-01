"""What the registry of official sources accepts, and what it says of a source on a given day."""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from learniverse.modules.sources.adapters.written import WrittenSources
from learniverse.modules.sources.domain import USES, BadRegistry, allowed, state

DAY = date(2027, 1, 1)
PAGE = "https://example.org/program"
UNKNOWN = {"uses": dict.fromkeys(USES, "unknown"), "licence": None, "stated_at": None, "read_on": None}
REVIEW = {"by": "A. Teacher, school inspector", "on": "2026-12-20", "until": "2027-06-01"}


def entry(**changes: object) -> dict[str, Any]:
    """A program that was read, and that nobody reviewed."""
    return {
        "id": "xx-maths-2025",
        "authority": "Ministry of an invented country",
        "jurisdiction": "XX",
        "languages": ["en"],
        "kind": "program",
        "title": "Mathematics",
        "url": PAGE,
        "edition": None,
        "published_on": "2025-03-01",
        "applies_from": "2025-09-01",
        "applies_until": None,
        "read_on": "2026-12-20",
        "sha256": None,
        "depends_on": [],
        "replaced_by": None,
        "rights": UNKNOWN,
        "review": None,
        **changes,
    }


def rights(**changes: object) -> dict[str, Any]:
    """`index` is allowed by a page that was read, `store` is refused."""
    uses = {**UNKNOWN["uses"], "index": "allowed", "store": "refused"}  # type: ignore[dict-item]
    return {"uses": uses, "licence": "Open", "stated_at": PAGE, "read_on": "2026-12-20", **changes}


def registry(folder: Path, *entries: dict[str, Any]) -> WrittenSources:
    (folder / "registry.json").write_text(json.dumps(entries), encoding="utf-8")
    return WrittenSources(folder / "registry.json")


def only(folder: Path, **changes: object) -> Any:
    [source] = registry(folder, entry(**changes)).all()
    return source


NOT_READ = {"read_on": None, "published_on": None, "applies_from": None}


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({}, "unreviewed"),
        ({"review": REVIEW}, "reviewed"),
        ({"review": {**REVIEW, "until": "2027-01-01"}}, "reviewed"),
        ({"review": {**REVIEW, "until": "2026-12-31"}}, "to_review_again"),
        (NOT_READ, "not_read"),
        ({"review": REVIEW, "applies_from": "2027-01-02"}, "not_in_force_yet"),
        ({"review": REVIEW, "applies_from": "2027-01-01"}, "reviewed"),
        ({"review": REVIEW, "applies_until": "2026-12-31"}, "out_of_date"),
        ({"review": REVIEW, "applies_until": "2027-01-01"}, "reviewed"),
    ],
)
def test_the_state_is_the_one_of_a_day(tmp_path: Path, changes: dict[str, object], expected: str) -> None:
    assert state(only(tmp_path, **changes), DAY) == expected


def test_a_replaced_edition_stays_and_says_what_follows(tmp_path: Path) -> None:
    old = entry(review=REVIEW, replaced_by="xx-maths-2027")
    first, second = registry(tmp_path, old, entry(id="xx-maths-2027", review=REVIEW)).all()
    assert (state(first, DAY), first.replaced_by) == ("out_of_date", second.id)
    assert state(second, DAY) == "reviewed"


def test_only_a_right_that_was_read_allows(tmp_path: Path) -> None:
    assert allowed(only(tmp_path)) == []
    assert allowed(only(tmp_path, rights=rights())) == ["index"]


@pytest.mark.parametrize(
    "wrong",
    [
        {"rights": rights(stated_at=None)},
        {"rights": rights(read_on=None)},
        {"rights": rights(stated_at="http://example.org")},
        {"rights": rights(uses={"index": "allowed"})},
        {"rights": rights(uses={**rights()["uses"], "sell": "unknown"})},
        {"rights": rights(uses={**rights()["uses"], "index": "probably"})},
        {**NOT_READ, "review": REVIEW},
        {**NOT_READ, "published_on": "2025-03-01"},
        {**NOT_READ, "applies_from": "2025-09-01"},
        {**NOT_READ, "applies_until": "2028-09-01"},
        {**NOT_READ, "sha256": "a" * 64},
        {"review": {**REVIEW, "by": " "}},
        {"review": {**REVIEW, "until": "2026-12-19"}},
        {"review": {**REVIEW, "on": "2026-12-19"}},
        {"applies_until": "2025-08-31"},
        {"url": "http://example.org"},
        {"url": "javascript:alert(1)"},
        {"id": "With Spaces"},
        {"jurisdiction": "Invented"},
        {"languages": []},
        {"languages": ["en", "English"]},
        {"sha256": "abc"},
        {"replaced_by": "nobody"},
        {"replaced_by": "xx-maths-2025"},
        {"depends_on": ["nobody"]},
        {"kind": "blog"},
        {"note": "something more"},
    ],
    ids=lambda wrong: "-".join(wrong),
)
def test_an_entry_that_breaks_a_rule_stops_the_process(tmp_path: Path, wrong: dict[str, object]) -> None:
    with pytest.raises(BadRegistry, match=r"xx-maths-2025|With Spaces|entry 0"):
        registry(tmp_path, entry(**wrong))


def test_an_id_is_used_once(tmp_path: Path) -> None:
    with pytest.raises(BadRegistry, match="xx-maths-2025"):
        registry(tmp_path, entry(), entry(title="Another one"))


def test_the_registry_of_the_application_says_no_more_than_what_was_read() -> None:
    sources = {source.id: source for source in WrittenSources().all()}
    assert {source.jurisdiction for source in sources.values()} == {"FR", "GB-ENG", "CA-BC", "US-CA"}
    # Changes only when a named and qualified person has reviewed a source, or read a license.
    assert {source.review for source in sources.values()} == {None}
    assert [id for id, source in sources.items() if allowed(source)] == []
    assert {id for id, source in sources.items() if state(source, DAY) == "not_read"} == {
        "fr-maths-cycle-2-2024",
        "us-ca-maths-3-nf-3-d",
    }
