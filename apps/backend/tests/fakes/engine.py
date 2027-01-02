"""A search engine that remembers what it received, and brings what a test wants."""

from collections.abc import Callable

from learniverse.kernel.language import Language
from learniverse.modules.ingest.public import Candidate


class FakeEngine:
    name = "fake"

    def __init__(self) -> None:
        self.asked: list[tuple[str, Language]] = []
        self.brings = [Candidate("https://maths.example/parts", "Parts of a cake", "Cut it in four.")]
        self.meanwhile: Callable[[], object] = lambda: None

    async def find(self, words: str, language: Language) -> list[Candidate]:
        self.asked.append((words, language))
        self.meanwhile()
        return self.brings
