"""The words that can leave for a search engine, from the file next to this module. See ADR 0062."""

import json
from pathlib import Path
from typing import get_args

from pydantic import TypeAdapter, ValidationError

from learniverse.kernel.language import Language
from learniverse.modules.ingest.domain.readings import one_line
from learniverse.modules.ingest.domain.searches import BadWords, OurWords, Sort

WORDS = Path(__file__).parent.parent / "content" / "words.json"
OURS = TypeAdapter(OurWords)


class WrittenWords:
    """Read once. A wrong list stops the process when it starts."""

    def __init__(self, file: Path = WORDS) -> None:
        written = json.loads(file.read_text(encoding="utf-8"))
        try:
            self._words = OURS.validate_python(written)
            whole = OURS.dump_python(self._words, mode="json") == written and _whole(self._words)
        except (ValidationError, ValueError) as wrong:
            raise BadWords(f"{file.name}: {wrong}") from None
        if not whole:
            raise BadWords(f"{file.name}: something is missing, or is not read as written")

    def all(self) -> OurWords:
        return self._words


def _whole(words: OurWords) -> bool:
    said = [*words.skills.values(), *words.kinds.values()]
    return (
        bool(words.skills)
        and set(words.kinds) == set(get_args(Sort))
        and all(set(one) == set(get_args(Language)) for one in said)
        and all(one_line(word) == word for one in said for word in one.values())
    )
