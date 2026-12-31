"""What this module needs from the outside."""

from collections.abc import Mapping
from typing import Any, Protocol

from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.exports.domain import Page, Paper


class Renderer(Protocol):
    """Makes a file from a document that this person may read: the right is checked before.

    Raises `Unavailable` when no whole file can be made now.
    """

    async def pdf(
        self, page: Page, language: Language, paper: Paper, document: Mapping[str, Any]
    ) -> bytes: ...


class Files(Protocol):
    """Files of documents that are the same for everybody. Never one about a person."""

    async def find(self, actor: Actor, digest: str) -> bytes | None:
        """None when it was never made, is too old, or is not for this person."""
        ...

    async def keep(self, actor: Actor, digest: str, content: bytes, *, adults_only: bool) -> None:
        """Does nothing when somebody else kept it in the meantime."""
        ...
