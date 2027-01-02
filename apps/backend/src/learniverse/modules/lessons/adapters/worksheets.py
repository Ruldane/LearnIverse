"""Worksheets and answer keys in words, in separate files next to this module, one for each language."""

import json
from pathlib import Path
from typing import Any, get_args

from learniverse.kernel.language import Language
from learniverse.modules.lessons.ports import KeyTexts, SheetTexts

CONTENT = Path(__file__).parent.parent / "content"


class WrittenWorksheets:
    """Read once. A missing or unknown text stops the process when it starts, not a print."""

    def __init__(self) -> None:
        languages: tuple[Language, ...] = get_args(Language)
        self._sheets = {one: SheetTexts(**_read(f"worksheet.{one}.json")) for one in languages}
        self._keys = {one: KeyTexts(**_read(f"answer-key.{one}.json")) for one in languages}

    def of_sheet(self, language: Language) -> SheetTexts:
        return self._sheets[language]

    def of_key(self, language: Language) -> KeyTexts:
        return self._keys[language]


def _read(name: str) -> dict[str, Any]:
    written: dict[str, Any] = json.loads((CONTENT / name).read_text(encoding="utf-8"))
    return written
