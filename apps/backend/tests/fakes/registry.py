"""An invented country: a program, and a guide that explains it. Both were read and reviewed."""

from datetime import date
from typing import Any

from learniverse.modules.sources.domain import USES, Look, Review, Rights, Source

PROGRAM, GUIDE, UNREAD = "xx-program", "xx-guide", "yy-program"
REVIEW = Review("A. Teacher, school inspector", date(2026, 12, 20), date(2027, 6, 1))


def source(id: str, **changes: Any) -> Source:
    fields: dict[str, Any] = {
        "id": id,
        "authority": "Ministry of an invented country",
        "jurisdiction": "XX",
        "languages": ["en"],
        "kind": "program",
        "title": id,
        "url": "https://example.org/program",
        "edition": None,
        "published_on": None,
        "applies_from": None,
        "applies_until": None,
        "read_on": date(2026, 12, 20),
        "sha256": None,
        "depends_on": [],
        "replaced_by": None,
        "rights": Rights(dict.fromkeys(USES, "unknown"), None, None, None),
        "review": REVIEW,
    }
    return Source(**{**fields, **changes})


class FakeLooks:
    """Nobody looked again, unless the test says so."""

    def __init__(self, looks: dict[str, Look] | None = None) -> None:
        self._looks = looks or {}

    async def all(self) -> dict[str, Look]:
        return self._looks


class FakeRegistry:
    """`changes` are fields to change, for each source."""

    def __init__(self, **changes: dict[str, Any]) -> None:
        self._sources = [
            source(PROGRAM, **changes.get("program", {})),
            source(GUIDE, **{"kind": "guidance", "depends_on": [PROGRAM], **changes.get("guide", {})}),
            source(UNREAD, jurisdiction="YY", read_on=None, review=None),
        ]

    def all(self) -> list[Source]:
        return self._sources
