"""Invented pages, as pictures and as PDF files. Nobody wrote them, and no child is in them."""

import io
from collections.abc import Sequence

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
EXERCISE = (
    "Exercice 4. Les fractions",
    "Léa partage un gâteau en 6 parts égales.",
    "Qui a mangé la plus grande part ?",
    "Calculate the sum of both numbers.",
)
# The letters that a hand made PDF can hold without a font of its own.
PLAIN = ("Exercice 4. Les fractions", "Qui mange la plus grande part ?", "Calculate the sum of both numbers.")
A4 = (0, 0, 595, 842)


def page(
    lines: Sequence[str] = EXERCISE, mode: str = "L", paper: object = 255, ink: object = 20
) -> Image.Image:
    picture = Image.new(mode, (2480, 1800), paper)  # type: ignore[arg-type]
    pen = ImageDraw.Draw(picture)
    for number, line in enumerate(lines):
        pen.text((200, 200 + number * 120), line, fill=ink, font=ImageFont.truetype(FONT, 52))  # type: ignore[arg-type]
    return picture


def dense(lines: int = 60) -> Image.Image:
    """Slow to read, like a page of a school book."""
    picture = Image.new("L", (2480, 3508), 255)
    pen = ImageDraw.Draw(picture)
    sentence = "Le petit chat traverse la grande rue et regarde les voitures devant la maison rouge."
    for number in range(lines):
        pen.text((150, 100 + number * 55), sentence, fill=10, font=ImageFont.truetype(FONT, 36))
    return picture


def shaded(picture: Image.Image) -> Image.Image:
    """Light on one side, the shadow of a hand on the other."""
    shadow = Image.linear_gradient("L").rotate(90).resize(picture.size)
    return ImageChops.multiply(picture, shadow.point(lambda value: 40 + value * 0.84))


def grainy(picture: Image.Image) -> Image.Image:
    """Taken in the evening."""
    soft = picture.filter(ImageFilter.GaussianBlur(1.5))
    return ImageChops.add(soft, Image.effect_noise(picture.size, 10), offset=-128)


def saved(picture: Image.Image, form: str = "PNG", **options: object) -> bytes:
    content = io.BytesIO()
    picture.save(content, form, **options)
    return content.getvalue()


def turned(picture: Image.Image) -> bytes:
    """What a telephone held on its side writes: the picture lies down, and a mark says how to stand it up."""
    marks = Image.Exif()
    marks[0x0112] = 6
    return saved(picture.rotate(90, expand=True), "JPEG", quality=92, exif=marks)


def scanned(*pictures: Image.Image) -> bytes:
    content = io.BytesIO()
    pictures[0].save(content, "PDF", save_all=True, append_images=pictures[1:], resolution=300)
    return content.getvalue()


def objects(*bodies: bytes, trailer: bytes = b"") -> bytes:
    content, places = b"%PDF-1.4\n", []
    for number, body in enumerate(bodies, 1):
        places.append(len(content))
        content += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    table = b"".join(b"%010d 00000 n \n" % place for place in places)
    size = len(bodies) + 1
    return content + (
        b"xref\n0 %d\n0000000000 65535 f \n%strailer\n<</Size %d/Root 1 0 R%s>>\nstartxref\n%d\n%%%%EOF"
        % (size, table, size, trailer, len(content))
    )


def stream(body: bytes, about: bytes = b"") -> bytes:
    return b"<</Length %d%s>>stream\n%s\nendstream" % (len(body), about, body)


def written(
    lines: Sequence[str] = PLAIN,
    *,
    pages: int = 1,
    about: bytes = b"",
    picture: Image.Image | None = None,
    strips: int = 1,
) -> bytes:
    """A PDF that holds its text. `picture` covers the page, under the text, or each strip of it."""
    words = b" ".join(b"0 -40 Td (%s) Tj" % line.encode("latin-1") for line in lines)
    high = 842 // strips
    drawing = b"".join(b"q 595 0 0 %d 0 %d cm /Im0 Do Q " % (high, high * n) for n in range(strips))
    drawing = drawing if picture else b""
    bodies = [
        b"<</Type/Catalog/Pages 2 0 R>>",
        b"<</Type/Pages/Count %d/Kids[%s]>>" % (pages, b" ".join(b"%d 0 R" % (6 + n) for n in range(pages))),
        b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
        stream(drawing + b"BT /F1 20 Tf 72 740 Td %s ET" % words),
        _picture(picture or Image.new("L", (1, 1))),
    ]
    sheet = (
        b"<</Type/Page/Parent 2 0 R/MediaBox[%d %d %d %d]%s/Contents 4 0 R"
        b"/Resources<</Font<</F1 3 0 R>>/XObject<</Im0 5 0 R>>>>>>" % (*A4, about)
    )
    return objects(*bodies, *[sheet] * pages)


def _picture(picture: Image.Image) -> bytes:
    about = b"/Type/XObject/Subtype/Image/ColorSpace/DeviceGray/BitsPerComponent 8/Filter/DCTDecode"
    size = b"/Width %d/Height %d" % picture.size
    return stream(saved(picture.convert("L"), "JPEG"), about + size)


def locked() -> bytes:
    """It asks for a password, and no password opens it."""
    return objects(
        b"<</Type/Catalog/Pages 2 0 R>>",
        b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
        b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 99 99]>>",
        b"<</Filter/Standard/V 1/R 2/P -4/O<%s>/U<%s>>>" % (b"41" * 32, b"42" * 32),
        trailer=b"/Encrypt 4 0 R/ID[<00><00>]",
    )
