"""The text of a web page, cut into sheets that a person can read, and that can leave one at a time."""

import time

import pytest

from learniverse.modules.ingest.domain.readings import sound
from learniverse.modules.ingest.domain.sheets import SHEET_BYTES, laid_out
from learniverse.modules.ingest.public import CannotRead, Refused, examine
from learniverse.modules.lessons.domain import MOST_PAGE_BYTES

SENTENCE = "Léa partage un gâteau en parts égales."


def sheets(text: str) -> list[list[str]]:
    opened = laid_out(text.encode())
    assert sound(opened.pages)
    assert opened.pictures == [None] * len(opened.pages)
    return [[line.text for line in page] for page in opened.pages]


def test_a_short_text_is_one_sheet_in_its_order() -> None:
    assert sheets("Le gâteau\nUn.\nDeux.") == [["Le gâteau", "Un.", "Deux."]]
    [page] = laid_out(b"Un\nDeux\nTrois\nQuatre").pages
    assert [(line.left, line.top, line.width, line.height) for line in page] == [
        (0, 0, 1, 0.25), (0, 0.25, 1, 0.25), (0, 0.5, 1, 0.25), (0, 0.75, 1, 0.25),
    ]  # fmt: skip
    assert {(line.how, line.score) for line in page} == {("written", None)}


def test_two_sheets_can_leave_together_in_one_lesson() -> None:
    pages = sheets("\n".join([SENTENCE * 3] * 40))
    assert len(pages) > 2
    for page in pages:
        assert len("\n".join(page).encode()) <= SHEET_BYTES <= MOST_PAGE_BYTES // 2
    assert [line for page in pages for line in page] == [SENTENCE * 3] * 40
    # Ten letters with the end of the line, and the last line has none.
    assert len(sheets("\n".join(["a" * 9] * 300))[0]) == (SHEET_BYTES + 1) // 10


def test_a_long_paragraph_is_cut_between_two_sentences() -> None:
    paragraph = " ".join([SENTENCE] * 100)
    pages = sheets(paragraph)
    assert len(pages) == 3
    assert [len(page) for page in sheets("Pourquoi ? " + paragraph)] == [1, 1, 1]
    assert " ".join(line for page in pages for line in page) == paragraph
    assert all(line.endswith("égales.") for page in pages for line in page)


@pytest.mark.parametrize("word", ["mot", "é" * 5000, "分数" * 2000])
def test_without_a_sentence_it_is_cut_between_two_words_then_anywhere(word: str) -> None:
    text = " ".join([word] * 1000) if len(word) < 9 else word
    found = [line for page in sheets(text) for line in page]
    assert "".join(found).replace(" ", "") == text.replace(" ", "")
    if word == "mot":
        assert {piece for line in found for piece in line.split()} == {"mot"}


def test_a_book_is_refused_and_never_cut() -> None:
    line = "a" * SHEET_BYTES
    assert len(sheets("\n".join([line] * 150))) == 150
    with pytest.raises(CannotRead) as refusal:
        laid_out("\n".join([line] * 151).encode())
    assert refusal.value.code == "too_many_pages"


def test_the_largest_text_takes_a_moment() -> None:
    for text in (b"a" * 1_000_000, b"a b. " * 200_000, b"a\n" * 500_000):
        began = time.monotonic()
        with pytest.raises(CannotRead):
            laid_out(text)
        assert time.monotonic() - began < 5


def test_a_text_is_kept_as_it_is() -> None:
    content = "Le gâteau\n3/4 ¾ x² […]".encode()
    assert examine("text/plain", content).content == content


@pytest.mark.parametrize(
    "content",
    [b"", b"\n", b"Un\n\nDeux", b"Un\n", b"Un\r\nDeux", b"a\x00b", b"\xff\xfe", b"a\x1b[2J", b" a", b"...",
     "a\u202eb".encode(), "a\u200bb".encode()],
)  # fmt: skip
def test_what_is_not_lines_of_text_is_refused(content: bytes) -> None:
    with pytest.raises(Refused) as refusal:
        examine("text/plain", content)
    assert refusal.value.code == "not_that_type"
