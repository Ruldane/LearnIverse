"""A renderer that remembers what it received, and that can be stopped."""

from collections.abc import Mapping
from typing import Any

from learniverse.kernel.errors import Unavailable
from learniverse.kernel.language import Language
from learniverse.modules.exports.public import Page, Paper

type Received = tuple[Page, Language, Paper, Mapping[str, Any]]


class FakeRenderer:
    def __init__(self) -> None:
        self.received: list[Received] = []
        self.stopped = False

    async def pdf(self, page: Page, language: Language, paper: Paper, document: Mapping[str, Any]) -> bytes:
        self.received.append((page, language, paper, document))
        if self.stopped:
            raise Unavailable("renderer")
        return b"%PDF-1.4 " + page.encode()
