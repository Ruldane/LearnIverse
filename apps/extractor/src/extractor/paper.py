"""A PDF, one page after the other, with Poppler. A page that holds its text is not recognised."""

import re
from pathlib import Path

from PIL import Image

from extractor.lines import Line, lines
from extractor.programs import CannotRead, run
from extractor.recognition import LONG_SIDE, recognised

MOST_PAGES = 150
# Fewer words than this on top of a large picture: a scan with a number or an address at its foot.
FEW_WORDS = 25
LARGE = 0.5
PAGES = re.compile(r"^Pages:\s+(\d+)$", re.MULTILINE)
SIZE = re.compile(r"^Page\s+\d+ size:\s+([\d.]+) x ([\d.]+) pts", re.MULTILINE)
TURN = re.compile(r"^Page\s+\d+ rot:\s+(\d+)$", re.MULTILINE)


def read_paper(folder: Path, name: str) -> list[list[Line]]:
    pages = PAGES.search(run(folder, "pdfinfo", name))
    if pages is None or not int(pages[1]):
        raise CannotRead("unreadable")
    if int(pages[1]) > MOST_PAGES:
        raise CannotRead("too_many_pages")
    return [_page(folder, name, number) for number in range(1, int(pages[1]) + 1)]


def _page(folder: Path, name: str, number: int) -> list[Line]:
    only = ("-f", str(number), "-l", str(number))
    width, height = _size(run(folder, "pdfinfo", *only, name))
    # The part that a person sees, here and in the picture below: places are shares of it.
    table = run(folder, "pdftotext", "-cropbox", "-tsv", *only, name, "-")
    written = lines(table, width, height, "written")
    words = sum(len(line.text.split()) for line in written)
    if words >= FEW_WORDS:
        return written
    covered = _pictures(run(folder, "pdfimages", "-list", *only, name))
    return written if words and covered < LARGE * width * height else _seen(folder, name, only)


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


def _seen(folder: Path, name: str, only: tuple[str, ...]) -> list[Line]:
    shown = ("-cropbox", "-gray", "-scale-to", str(LONG_SIDE), "-singlefile")
    run(folder, "pdftoppm", *shown, *only, name, "page")
    with Image.open(folder / "page.pgm", formats=["PPM"]) as picture:
        picture.load()
    return recognised(folder, picture)
