"""What this module needs from the outside."""

from collections.abc import Mapping
from typing import Any, Protocol

from learniverse.kernel.language import Language
from learniverse.modules.exports.domain import Page, Paper


class Renderer(Protocol):
    """Makes a file from a document that this person may read: the right is checked before.

    Raises `Unavailable` when no whole file can be made now.
    """

    async def pdf(
        self, page: Page, language: Language, paper: Paper, document: Mapping[str, Any]
    ) -> bytes: ...
