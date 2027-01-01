"""What is read on a page, with the real programs."""

import subprocess
from difflib import SequenceMatcher

import pytest
from PIL import Image

from tests.conftest import Client
from tests.papers import (
    EXERCISE,
    PLAIN,
    grainy,
    locked,
    objects,
    page,
    saved,
    scanned,
    shaded,
    turned,
    written,
)

PDF, JPEG, PNG = "application/pdf", "image/jpeg", "image/png"
WRITTEN = list(EXERCISE)


def box(line: dict[str, float]) -> tuple[float, ...]:
    return tuple(line[side] for side in ("left", "top", "width", "height"))


def shown(content: bytes) -> bytes:
    """The first page, as somebody sees it."""
    command = ["pdftoppm", "-cropbox", "-singlefile", "-png", "-r", "200", "-"]
    return subprocess.run(command, input=content, capture_output=True, check=True).stdout


@pytest.mark.parametrize(
    ("content", "kind"),
    [
        (saved(page()), PNG),
        (saved(page(), "JPEG", quality=85), JPEG),
        (turned(page()), JPEG),
        (saved(page().rotate(90, expand=True)), PNG),
        (saved(shaded(page()), "JPEG", quality=92), JPEG),
        (saved(page().resize((1000, 726))), PNG),
        (saved(page(paper=20, ink=250)), PNG),
        (saved(page(mode="RGBA", paper=(0, 0, 0, 0), ink=(0, 0, 0, 255))), PNG),
        (saved(page().convert("I").point(lambda value: value * 257).convert("I;16")), PNG),
        (saved(page().convert("P")), PNG),
        (saved(page().resize((7000, 5081))), PNG),
        (scanned(page()), PDF),
    ],
    ids=[
        "png",
        "photo",
        "turned",
        "on its side",
        "shadow",
        "small",
        "white on black",
        "glass",
        "16 bits",
        "palette",
        "large",
        "scan",
    ],
)
def test_a_printed_page_gives_its_lines_in_order(client: Client, content: bytes, kind: str) -> None:
    [lines] = client.pages(content, kind)
    assert [line["text"] for line in lines] == WRITTEN
    for line in lines:
        assert line["how"] == "recognised"
        assert type(line["score"]) is int
        assert 0 <= line["score"] <= 100


def test_a_photo_taken_in_the_evening_is_read(client: Client) -> None:
    """The grain is never twice the same, so a comma more or less is not a failure."""
    [lines] = client.texts(saved(grainy(shaded(page())), "JPEG", quality=85), JPEG)
    assert SequenceMatcher(None, "\n".join(lines), "\n".join(WRITTEN)).ratio() > 0.95, lines


def test_a_line_has_its_place_on_the_page_as_it_is_shown(client: Client) -> None:
    [upright] = client.pages(saved(page()))
    left, top, width, height = box(upright[1])
    assert left == pytest.approx(200 / 2480, abs=0.01)
    assert top == pytest.approx(330 / 1800, abs=0.02)
    assert 0.35 < width < 0.6
    assert 0.01 < height < 0.05
    [stood_up] = client.pages(turned(page()), JPEG)
    for one, other in zip(upright, stood_up, strict=True):
        assert box(one) == pytest.approx(box(other), abs=0.01)


def test_a_page_on_its_side_keeps_the_places_of_the_picture(client: Client) -> None:
    """Turned to the left: the first line stands at the left side, and is higher than it is wide."""
    [lines] = client.pages(saved(page().rotate(90, expand=True)))
    left, _, width, height = box(lines[0])
    assert left == pytest.approx(210 / 1800, abs=0.02)
    assert height > 5 * width


def test_a_pdf_that_holds_its_text_is_not_recognised(client: Client) -> None:
    [lines] = client.pages(written(), PDF)
    assert [line["text"] for line in lines] == list(PLAIN)
    assert {(line["how"], line["score"]) for line in lines} == {("written", None)}


@pytest.mark.parametrize(
    "about",
    [b"", b"/Rotate 90", b"/Rotate 270", b"/CropBox[50 400 550 800]", b"/Rotate 90/CropBox[50 400 550 800]"],
)
def test_the_two_ways_of_reading_agree_on_the_places(client: Client, about: bytes) -> None:
    """The same page, once with its text and once as a picture of it made by the tool that shows it."""
    content = written(about=about)
    [told] = client.pages(content, PDF)
    [seen] = client.pages(shown(content), PNG)
    places = [{line["text"]: box(line) for line in lines} for lines in (told, seen)]
    assert set(places[0]) == set(PLAIN) == set(places[1])
    for text in PLAIN:
        assert places[0][text] == pytest.approx(places[1][text], abs=0.025)


def test_each_page_of_a_pdf_is_read_in_the_way_that_it_needs(client: Client) -> None:
    sheet = Image.new("L", (2480, 3508), 255)
    sheet.paste(page(), (0, 1200))
    footer = written(["Page 12"], picture=sheet)
    [lines] = client.pages(footer, PDF)
    assert {line["how"] for line in lines} == {"recognised"}
    assert "Exercice 4. Les fractions" in [line["text"] for line in lines], "only the footer was read"
    assert client.texts(written(pages=3), PDF) == [list(PLAIN)] * 3
    blank = Image.new("L", (2480, 1800), 255)
    assert client.texts(scanned(page(), blank, page()), PDF) == [WRITTEN, [], WRITTEN]


def test_a_scan_in_strips_is_a_scan(client: Client) -> None:
    [lines] = client.pages(written(["Page 12"], picture=page(), strips=2), PDF)
    assert {line["how"] for line in lines} == {"recognised"}


def test_a_page_with_its_text_on_a_picture_is_not_recognised(client: Client) -> None:
    """A school book with a drawing behind the words."""
    text = [f"{number}. {PLAIN[1]}" for number in range(8)]
    [lines] = client.pages(written(text, picture=page()), PDF)
    assert {line["how"] for line in lines} == {"written"}


def test_what_a_scan_hides_is_not_read(client: Client) -> None:
    sheet = Image.new("L", (2480, 3508), 255)
    sheet.paste(page(), (0, 0))
    sheet.paste(page(), (0, 1700))
    hidden = written([], picture=sheet, about=b"/CropBox[0 0 595 430]")
    [lines] = client.pages(hidden, PDF)
    assert [line["text"] for line in lines] == WRITTEN


def test_a_picture_without_a_word_is_an_empty_page(client: Client) -> None:
    assert client.pages(saved(Image.new("RGB", (800, 600), "white"))) == [[]]


@pytest.mark.parametrize(
    ("content", "kind", "code"),
    [
        (saved(page())[:-9000], PNG, "unreadable"),
        (b"\xff\xd8 not a photo \xff\xd9", JPEG, "unreadable"),
        (saved(page(), "GIF"), PNG, "unreadable"),
        (saved(page()), JPEG, "unreadable"),
        (b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\nstartxref\n9\n%%EOF\n", PDF, "unreadable"),
        (
            objects(b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[]/Count 0>>"),
            PDF,
            "unreadable",
        ),
        (locked(), PDF, "locked"),
        (written(pages=151), PDF, "too_many_pages"),
        (saved(Image.new("1", (20_000, 20_000))), PNG, "unreadable"),
    ],
    ids=[
        "cut",
        "false photo",
        "gif",
        "other kind",
        "hollow",
        "no page",
        "locked",
        "151 pages",
        "400 million",
    ],
)
def test_what_cannot_be_read_has_a_code(client: Client, content: bytes, kind: str, code: str) -> None:
    assert client.ask(content, kind) == (422, {"code": code})
    assert client.texts(saved(page())) == [WRITTEN], "the next one is harmed"


def test_150_pages_are_read(client: Client) -> None:
    assert len(client.pages(written(pages=150), PDF)) == 150


def test_the_largest_picture_that_is_kept_fits_in_the_memory(client: Client) -> None:
    [lines] = client.pages(saved(page().resize((9390, 6815)).convert("RGBA")))
    assert [line["text"] for line in lines] == WRITTEN


def test_characters_that_are_not_text_are_left_out(client: Client) -> None:
    [lines] = client.pages(written(["Une\x00 ligne\x07 propre"]), PDF)
    assert all(character.isprintable() for line in lines for character in line["text"])
    assert "propre" in lines[0]["text"]
