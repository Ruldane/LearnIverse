"""The picture of each page of a PDF, that a person compares with its text."""

import io
from pathlib import Path

import pytest
from PIL import Image

from extractor import paper
from extractor.programs import CannotRead, Code, run
from tests.conftest import Client
from tests.papers import EXERCISE, PLAIN, dense, page, saved, scanned, written

PDF = "application/pdf"
TURNED = [b"", b"/Rotate 90", b"/CropBox[50 400 550 800]", b"/Rotate 270/CropBox[50 400 550 800]"]


def opened(picture: bytes | None) -> Image.Image:
    assert picture
    with Image.open(io.BytesIO(picture), formats=["JPEG"]) as image:
        image.load()
    return image


def ink(picture: Image.Image) -> int:
    """How many dark points."""
    return sum(picture.convert("L").histogram()[:128])


@pytest.mark.parametrize("about", TURNED)
def test_the_ink_of_a_page_is_where_its_lines_are(client: Client, about: bytes) -> None:
    content = written(about=about)
    [lines] = client.pages(content, PDF)
    [picture] = map(opened, client.pictures(content))
    assert max(picture.size) == 2000
    assert len(lines) == len(PLAIN)
    for line in lines:
        across, down = picture.size
        # A letter can go a little over its line.
        over = 0.3 * min(line["width"] * across, line["height"] * down)
        left, top = line["left"] * across - over, line["top"] * down - over
        right = (line["left"] + line["width"]) * across + over
        bottom = (line["top"] + line["height"]) * down + over
        place = tuple(map(round, (left, top, right, bottom)))
        assert ink(picture.crop(place)) > 200, line
        picture.paste("white", place)
    assert ink(picture) == 0, "ink out of the lines"


def test_each_page_has_its_own_picture(client: Client) -> None:
    blank = Image.new("RGB", (2480, 1800), "white")
    red = Image.new("RGB", (2480, 1800), "red")
    content = scanned(page(mode="RGB", paper="white", ink="black"), blank, red)
    first, second, third = map(opened, client.pictures(content))
    assert {picture.size for picture in (first, second, third)} == {(2000, 1452)}
    assert ink(first) > 1000
    assert ink(second) == 0
    middle = third.convert("RGB").getpixel((1000, 700))
    assert isinstance(middle, tuple)
    assert (middle[0] > 200, middle[1] < 60) == (True, True), "the colour is lost"
    assert client.texts(content, PDF) == [list(EXERCISE), [], []]


def test_a_photo_has_no_other_picture(client: Client) -> None:
    """The file itself is shown."""
    assert client.pictures(saved(page()), "image/png") == [None]


def test_a_page_is_light_enough_to_be_shown_on_a_telephone(client: Client) -> None:
    [picture] = client.pictures(scanned(dense()))
    assert picture
    assert len(picture) < 700_000


def paper_of(folder: Path, content: bytes) -> list[paper.Page]:
    """In this process, so that a test can change what happens."""
    (folder / "document").write_bytes(content)
    return paper.read_paper(folder, "document")


def test_above_its_limit_a_booklet_keeps_its_text_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    content = written(pages=4)
    [one, *_] = paper_of(tmp_path, content)
    assert one.picture
    monkeypatch.setattr(paper, "MOST_BYTES", 2 * len(one.picture) + 10)
    pages = paper_of(tmp_path, content)
    assert [bool(page.picture) for page in pages] == [True, True, False, False]
    assert [[line.text for line in page.lines] for page in pages] == [list(PLAIN)] * 4


def test_no_page_is_drawn_after_the_one_that_was_too_much(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A light page would still fit. The work has an end, and a booklet has no holes."""
    monkeypatch.setattr(paper, "MOST_BYTES", 100_000)
    light = Image.new("L", (2480, 3508), "white")
    assert [page.picture for page in paper_of(tmp_path, scanned(dense(), light))] == [None, None]


@pytest.mark.parametrize(("code", "drawn"), [("unreadable", 3), ("too_slow", 1)])
def test_a_page_that_cannot_be_drawn_keeps_its_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, code: Code, drawn: int
) -> None:
    """A page that took all its time is not followed by others that would too."""
    asked = []

    def refused(folder: Path, *command: str) -> str:
        if command[0] != "pdftoppm":
            return run(folder, *command)
        asked.append(command)
        raise CannotRead(code)

    monkeypatch.setattr(paper, "run", refused)
    pages = paper_of(tmp_path, written(pages=3))
    assert [page.picture for page in pages] == [None] * 3
    assert [[line.text for line in page.lines] for page in pages] == [list(PLAIN)] * 3
    assert len(asked) == drawn
