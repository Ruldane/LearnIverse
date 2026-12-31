"""A file is made once, then the same one is given."""

import hashlib
import json
import logging
from collections.abc import Mapping
from typing import Any

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import Unavailable
from learniverse.kernel.language import Language
from learniverse.modules.exports.domain import FOR_ADULTS_ONLY, Page, Paper
from learniverse.modules.exports.ports import Files, Renderer

log = logging.getLogger(__name__)


class Exports:
    def __init__(self, files: Files, renderer: Renderer) -> None:
        self._files, self._renderer = files, renderer

    async def pdf(
        self, actor: Actor, page: Page, language: Language, paper: Paper, document: Mapping[str, Any]
    ) -> bytes:
        """`document` is one that this actor may read, the same for everybody: the right is checked before."""
        digest = _digest(page, language, paper, document)
        kept = await self._files.find(actor, digest)
        if kept is not None:
            return kept
        # No transaction is open while the renderer works.
        made = await self._renderer.pdf(page, language, paper, document)
        try:
            await self._files.keep(actor, digest, made, adults_only=page in FOR_ADULTS_ONLY)
        except Unavailable as error:
            log.warning("file given but not kept: %s", error)
        return made


def _digest(page: Page, language: Language, paper: Paper, document: Mapping[str, Any]) -> str:
    """The whole document, not its version: a text corrected without a new version is another file."""
    whole = json.dumps([page, language, paper, document], sort_keys=True)
    return hashlib.sha256(whole.encode()).hexdigest()
