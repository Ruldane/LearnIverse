"""A PDF, one page after the other, with Poppler. A page that holds its text is not recognised."""

import io
import re
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from extractor.lines import Line, lines
from extractor.programs import CannotRead, run
from extractor.recognition import LONG_SIDE, recognised

MOST_PAGES = 150
# Fewer words than this on top of a large picture: a scan with a number or an address at its foot.
FEW_WORDS = 25
LARGE = 0.5
# To compare a line with its picture, on a telephone too. All of them weigh no more than the largest document.
SHOWN_SIDE = 2000
QUALITY = 70
MOST_BYTES = 50_000_000
PAGES = re.compile(r"^Pages:\s+(\d+)$", re.MULTILINE)
SIZE = re.compile(r"^Page\s+\d+ size:\s+([\d.]+) x ([\d.]+) pts", re.MULTILINE)
TURN = re.compile(r"^Page\s+\d+ rot:\s+(\d+)$", re.MULTILINE)


@dataclass(frozen=True)
class Page:
    """`picture` is a JPEG of the whole page, as it is shown. None when it could not be made."""

    lines: list[Line]
    picture: bytes | None


def read_paper(folder: Path, name: str) -> list[Page]:
    pages = PAGES.search(run(folder, "pdfinfo", name))
    if pages is None or not int(pages[1]):
        raise CannotRead("unreadable")
    if int(pages[1]) > MOST_PAGES:
        raise CannotRead("too_many_pages")
    found: list[Page] = []
    room = MOST_BYTES
    for number in range(1, int(pages[1]) + 1):
        read, seen = _page(folder, name, number)
        picture, room = _shown(folder, name, number, seen, room) if room else (None, 0)
        found.append(Page(read, picture))
    return found


def _page(folder: Path, name: str, number: int) -> tuple[list[Line], Image.Image | None]:
    """Its lines, and its picture when it was needed to read them."""
    only = ("-f", str(number), "-l", str(number))
    width, height = _size(run(folder, "pdfinfo", *only, name))
    # The part that a person sees, here and in the picture below: places are shares of it.
    table = run(folder, "pdftotext", "-cropbox", "-tsv", *only, name, "-")
    written = lines(table, width, height, "written")
    words = sum(len(line.text.split()) for line in written)
    if words >= FEW_WORDS:
        return written, None
    covered = _pictures(run(folder, "pdfimages", "-list", *only, name))
    if words and covered < LARGE * width * height:
        return written, None
    seen = _drawn(folder, name, number, LONG_SIDE)
    return recognised(folder, seen.convert("L")), seen


def _shown(
    folder: Path, name: str, number: int, seen: Image.Image | None, room: int
) -> tuple[bytes | None, int]:
    """The picture for a person, and the room that stays for the next pages. The text is good without it."""
    try:
        picture = seen or _drawn(folder, name, number, SHOWN_SIDE)
    except CannotRead as refusal:
        # After a page that took all its time, the others would too.
        return None, 0 if refusal.code == "too_slow" else room
    picture.thumbnail((SHOWN_SIDE, SHOWN_SIDE))
    content = io.BytesIO()
    picture.save(content, "JPEG", quality=QUALITY, optimize=True)
    size = content.tell()
    return (content.getvalue(), room - size) if size <= room else (None, 0)


def _drawn(folder: Path, name: str, number: int, side: int) -> Image.Image:
    only = ("-f", str(number), "-l", str(number), "-singlefile")
    run(folder, "pdftoppm", "-cropbox", "-scale-to", str(side), *only, name, "page")
    try:
        with Image.open(folder / "page.ppm", formats=["PPM"]) as picture:
            picture.load()
    except (OSError, ValueError, Image.DecompressionBombError):
        raise CannotRead("unreadable") from None
    return picture


def _size(about: str) -> tuple[float, float]:
    """As it is shown: the size that a PDF says is the one before the page is turned."""
    size, turn = SIZE.search(about), TURN.search(about)
    if size is None or not (float(size[1]) and float(size[2])):
        raise CannotRead("unreadable")
    width, height = float(size[1]), float(size[2])
    return (height, width) if turn and int(turn[1]) % 180 else (width, height)


def _pictures(table: str) -> float:
    """What the pictures of a page cover, in square points. Some scanners cut a page into strips."""
    covered = 0.0
    for row in table.splitlines()[2:]:
        cells = row.split()
        across, down = float(cells[12]), float(cells[13])
        if cells[2] == "image" and across and down:
            covered += (float(cells[3]) / across) * (float(cells[4]) / down) * 72 * 72
    return covered
