"""A photo or a scan, made ready to be recognised."""

from pathlib import Path

from PIL import Image, ImageOps

from extractor.lines import Line
from extractor.programs import CannotRead
from extractor.recognition import LONG_SIDE, recognised

FORMS = {"image/jpeg": "JPEG", "image/png": "PNG"}
# The application refuses more before it keeps a picture.
MOST_POINTS = 64_000_000


def read_picture(folder: Path, name: str, kind: str) -> list[Line]:
    try:
        ready = _ready(folder / name, FORMS[kind])
    except (OSError, ValueError, SyntaxError, MemoryError, Image.DecompressionBombError):
        raise CannotRead("unreadable") from None
    return recognised(folder, ready)


def _ready(path: Path, form: str) -> Image.Image:
    """Grey, on white paper, no larger than needed, and the way up that it is shown."""
    Image.MAX_IMAGE_PIXELS = None
    with Image.open(path, formats=[form]) as picture:
        if picture.width * picture.height > MOST_POINTS:
            raise CannotRead("unreadable")
        orientation = picture.getexif().get(0x0112, 1)
        # A JPEG opens directly in grey and at a smaller size: less memory.
        picture.draft("L", (LONG_SIDE, LONG_SIDE))
        grey = _grey(picture)
    grey.thumbnail((LONG_SIDE, LONG_SIDE))
    marks = Image.Exif()
    marks[0x0112] = orientation
    grey.info["exif"] = marks.tobytes()
    return ImageOps.exif_transpose(grey)


def _grey(picture: Image.Image) -> Image.Image:
    if picture.mode.startswith("I"):
        # 16 bits for each point. A plain conversion turns everything that is not black into white.
        return picture.point(lambda value: value * (1 / 256)).convert("L")
    if picture.has_transparency_data:
        clear = picture.convert("LA")
        paper = Image.new("L", picture.size, 255)
        paper.paste(clear.getchannel("L"), mask=clear.getchannel("A"))
        return paper
    return picture.convert("L")
