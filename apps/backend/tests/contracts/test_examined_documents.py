"""What a received file really is, and what is taken out of it before it is kept."""

import pytest

from learniverse.modules.ingest.public import Kind, Refused, examine
from tests.fakes.pictures import HOME, PDF, chunk, exif, jpeg, part, png

# A second size, small, in a file that is huge.
FRAME = part(0xC0, b"\x08\x00\x1e\x00\x28\x01\x01\x11\x00")


@pytest.mark.parametrize(
    ("kind", "content", "size"),
    [
        ("image/jpeg", jpeg(), (40, 30)),
        ("image/png", png(), (40, 30)),
        ("application/pdf", PDF, (None, None)),
    ],
)
def test_a_clean_file_is_kept_byte_for_byte(
    kind: Kind, content: bytes, size: tuple[int | None, int | None]
) -> None:
    examined = examine(kind, content)
    assert (examined.kind, examined.content, (examined.width, examined.height)) == (kind, content, size)


@pytest.mark.parametrize(
    ("kind", "content"),
    [
        ("image/jpeg", png()),
        ("image/png", jpeg()),
        ("application/pdf", jpeg()),
        ("image/jpeg", b"<html><script>alert(1)</script>"),
        ("application/pdf", b"\n" + PDF),
        ("image/png", b""),
    ],
)
def test_a_file_that_lies_about_its_type_is_refused(kind: Kind, content: bytes) -> None:
    with pytest.raises(Refused) as refused:
        examine(kind, content)
    assert refused.value.code == "not_that_type"


@pytest.mark.parametrize(
    ("kind", "content"),
    [
        ("image/jpeg", jpeg()[:-2]),
        ("image/jpeg", jpeg()[:30]),
        ("image/jpeg", b"\xff\xd8\xff\xd9"),
        ("image/jpeg", b"\xff\xd8" + part(0xC0, b"\x08\x00\x1e\x00\x28\x01") + b"\xff\xd9"),
        ("image/jpeg", jpeg(0, 30)),
        ("image/jpeg", b"\xff\xd8\xff\xdb\x00\x00" + jpeg()[2:]),
        ("image/jpeg", b"\xff\xd8\x00\x00" + jpeg()[2:]),
        ("image/jpeg", jpeg(9000, 9000, FRAME)),
        ("image/png", png(9000, 9000, chunk(b"IHDR", png()[16:29]))),
        ("image/png", png()[:-12]),
        ("image/png", png()[:-13] + b"\x00" + png()[-12:]),
        ("image/png", png(0, 30)),
        ("image/png", png()[:8] + png()[33:]),
        ("image/png", png()[:33] + chunk(b"IEND", b"")),
        ("application/pdf", PDF[:-7]),
    ],
)
def test_a_file_that_is_cut_or_broken_is_refused(kind: Kind, content: bytes) -> None:
    with pytest.raises(Refused) as refused:
        examine(kind, content)
    assert refused.value.code == "unreadable"


@pytest.mark.parametrize(("kind", "make"), [("image/jpeg", jpeg), ("image/png", png)])
def test_a_small_file_that_opens_into_a_huge_picture_is_refused(kind: Kind, make) -> None:  # type: ignore[no-untyped-def]
    assert examine(kind, make(8000, 8000)).width == 8000
    with pytest.raises(Refused) as refused:
        examine(kind, make(8000, 8001))
    assert refused.value.code == "too_many_points"


def test_a_photo_forgets_the_place_the_device_and_what_follows_it() -> None:
    hidden = [
        exif(),
        part(0xE1, b"http://ns.adobe.com/xap/1.0/\0" + HOME),
        part(0xE0, b"JFXX\0" + HOME),
        part(0xE0, b"JFIF\0\x01\x01\x00\x00\x01\x00\x01\x03\x02" + HOME),
        part(0xE2, b"MPF\0" + HOME),
        part(0xED, b"Photoshop 3.0\0" + HOME),
        part(0xFE, HOME),
    ]
    examined = examine("image/jpeg", jpeg(40, 30, *hidden, after=b"ftypmp42" + HOME))
    assert HOME not in examined.content
    assert b"ftyp" not in examined.content
    assert examined.content.endswith(b"\xff\xd9")


def test_one_picture_is_one_digest_wherever_it_was_taken() -> None:
    here, there = (examine("image/jpeg", jpeg(40, 30, part(0xFE, place))) for place in (HOME, b"elsewhere"))
    assert here.digest == there.digest == examine("image/jpeg", jpeg()).digest
    assert here.digest != examine("image/jpeg", jpeg(41, 30)).digest


def test_a_photo_keeps_its_colours() -> None:
    colours = [
        part(0xE0, b"JFIF\0\x01\x01\x00\x00\x01\x00\x01\x00\x00"),
        part(0xE2, b"ICC_PROFILE\0\x01\x01colours"),
        part(0xEE, b"Adobe\0\x64\0\0\0\0\x01"),
    ]
    content = jpeg(40, 30, *colours)
    assert examine("image/jpeg", content).content == content


@pytest.mark.parametrize("order", [">", "<"])
def test_a_photo_stays_the_right_way_up(order: str) -> None:
    examined = examine("image/jpeg", jpeg(40, 30, exif(6, order)))
    content = examined.content
    assert (examined.width, examined.height) == (30, 40), "as a person sees it"
    assert content.count(b"Exif\0\0") == 1
    assert b"\x01\x12\x00\x03\x00\x00\x00\x01\x00\x06" in content
    assert examine("image/jpeg", content).content == content


@pytest.mark.parametrize("orientation", [0, 1, 9])
def test_nothing_is_said_about_a_photo_that_is_already_straight(orientation: int) -> None:
    assert examine("image/jpeg", jpeg(40, 30, exif(orientation))).content == jpeg()


def test_a_picture_forgets_its_texts_and_what_follows_it() -> None:
    hidden = [chunk(name, HOME) for name in (b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME", b"prIv")]
    colours = chunk(b"gAMA", b"\x00\x00\xb1\x8f")
    examined = examine("image/png", png(40, 30, colours, *hidden, after=HOME))
    assert examined.content == png(40, 30, colours)
