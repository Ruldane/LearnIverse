"""The registry from the file next to this module. See docs/adr/0030."""

import json
from pathlib import Path

from pydantic import TypeAdapter, ValidationError

from learniverse.modules.sources.domain import BadRegistry, Source, check

REGISTRY = Path(__file__).parent.parent / "content" / "registry.json"
SOURCE = TypeAdapter(Source)


class WrittenSources:
    """Read once. A wrong entry stops the process when it starts, not the page of a family."""

    def __init__(self, file: Path = REGISTRY) -> None:
        entries = json.loads(file.read_text(encoding="utf-8"))
        self._sources = [_source(place, entry) for place, entry in enumerate(entries)]
        check(self._sources)

    def all(self) -> list[Source]:
        return self._sources


def _source(place: int, entry: object) -> Source:
    try:
        source = SOURCE.validate_python(entry)
    except ValidationError as wrong:
        raise BadRegistry(f"entry {place}: {wrong}") from None
    # A field that we do not know would be lost in silence: a limit that somebody wrote, for example.
    if SOURCE.dump_python(source, mode="json") != entry:
        raise BadRegistry(f"entry {place}: {source.id} has a field or a value that is not read as written")
    return source
