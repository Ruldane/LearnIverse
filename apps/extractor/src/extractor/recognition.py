"""Printed text on a picture, with Tesseract."""

from pathlib import Path

from PIL import Image, ImageFilter, ImageMath

from extractor.lines import Line, lines
from extractor.programs import run

# An A4 page at 300 points for each inch. More takes longer and reads no better.
LONG_SIDE = 3508
# Under this, a letter is too small to lose anything.
FINE = 2000
READY = "ready.pgm"


def recognised(folder: Path, picture: Image.Image) -> list[Line]:
    """French and English together: a page can hold both, and nobody is asked."""
    _even(picture).save(folder / READY)
    # 1: look for the way up of the page first.
    options = ("-l", "fra+eng", "--dpi", "300", "--psm", "1")
    return lines(run(folder, "tesseract", READY, "-", *options, "tsv"), *picture.size, "recognised")


def _even(picture: Image.Image) -> Image.Image:
    """White paper everywhere. Under the shadow of a hand, or with grain, Tesseract alone reads nothing."""
    if max(picture.size) >= FINE:
        picture = picture.filter(ImageFilter.MedianFilter(3))
    # The paper without its text: the lightest around each place, then smooth.
    small = picture.resize((max(picture.width // 16, 1), max(picture.height // 16, 1)))
    paper = small.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(6)).resize(picture.size)
    even: Image.Image = ImageMath.lambda_eval(
        lambda of: of["convert"](of["min"](of["seen"] * 255 / of["paper"], 255), "L"),
        seen=picture,
        paper=paper,
    )
    return even
