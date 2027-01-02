"""An invented search engine. It costs nothing, reaches nobody, and never looks like a real one."""

from learniverse.kernel.language import Language
from learniverse.modules.ingest.domain.searches import Candidate

SAID: dict[Language, tuple[str, str]] = {
    "en": (
        "Invented page {number}: {words}",
        "This page does not exist. It shows where a real one would be.",
    ),
    "fr": (
        "Page inventée {number} : {words}",
        "Cette page n\N{RIGHT SINGLE QUOTATION MARK}existe pas. Elle montre où serait une vraie.",
    ),
}


class InventedEngine:
    name = "fixture"

    async def find(self, words: str, language: Language) -> list[Candidate]:
        title, extract = SAID[language]
        return [
            # A name that leads nowhere, whoever asks (RFC 6761).
            Candidate(f"https://search.invalid/{number}", title.format(number=number, words=words), extract)
            for number in (1, 2, 3)
        ]
