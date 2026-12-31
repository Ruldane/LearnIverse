"""When a file is made, and when the one that was kept is given."""

import asyncio
import re
from collections.abc import Mapping
from typing import Any
from uuid import UUID

import pytest

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import Unavailable
from learniverse.kernel.language import Language
from learniverse.modules.exports.public import Exports, Page, Paper
from tests.fakes.kept import KeptInMemory
from tests.fakes.renderer import FakeRenderer

ANA = Actor(UUID(int=8))
SHEET = {"title": "A sheet", "exercises": [{"first": 5, "second": 3}]}


def ask(
    exports: Exports,
    page: Page = "worksheet",
    language: Language = "en",
    paper: Paper = "a4",
    document: Mapping[str, Any] = SHEET,
) -> bytes:
    return asyncio.run(exports.pdf(ANA, page, language, paper, document))


def test_the_same_file_is_made_once() -> None:
    kept, renderer = KeptInMemory(), FakeRenderer()
    exports = Exports(kept, renderer)
    assert ask(exports) == ask(exports) == b"%PDF-1.4 worksheet"
    # The same document, written in another order.
    ask(exports, document=dict(reversed(SHEET.items())))
    assert len(renderer.received) == 1
    renderer.stopped = True
    assert ask(exports) == b"%PDF-1.4 worksheet"


def test_what_changes_the_paper_makes_another_file() -> None:
    kept, renderer = KeptInMemory(), FakeRenderer()
    exports = Exports(kept, renderer)
    ask(exports)
    ask(exports, page="answers")
    ask(exports, language="fr")
    ask(exports, paper="letter")
    ask(exports, document={**SHEET, "title": "A corrected sheet"})
    assert len(renderer.received) == len(kept.files) == 5
    assert [adults_only for adults_only, _ in kept.files.values()] == [False, True, False, False, False]
    assert all(re.fullmatch(r"[0-9a-f]{64}", digest) for digest in kept.files)


def test_a_file_that_cannot_be_kept_is_given_all_the_same() -> None:
    renderer = FakeRenderer()
    assert ask(Exports(KeptInMemory(full=True), renderer)) == b"%PDF-1.4 worksheet"


def test_nothing_is_kept_when_nothing_was_made() -> None:
    kept, renderer = KeptInMemory(), FakeRenderer()
    renderer.stopped = True
    with pytest.raises(Unavailable):
        ask(Exports(kept, renderer))
    assert kept.files == {}
