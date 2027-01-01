"""The parts of a JPEG and of a PNG. Only those that draw the picture are kept.

The rest can say where a photo was taken, when and with which device, and hold a small copy from before a cut.
Nothing is decoded here: a file that is well built can still fail to open.
"""

import re
import struct
import zlib
from collections.abc import Iterator
from dataclasses import dataclass

from learniverse.modules.ingest.domain.refusals import Refused

END, SCAN, APP0, APP1, APP2, APP14, COMMENT = 0xD9, 0xDA, 0xE0, 0xE1, 0xE2, 0xEE, 0xFE
WITHOUT_BODY = frozenset({0x01, *range(0xD0, 0xD8)})
FRAMES = frozenset(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}
# Inside a scan, these bytes after 0xFF belong to the picture.
NEXT_PART = re.compile(rb"\xff[^\x00\xff\xd0-\xd7]", re.DOTALL)
ORIENTATION = 0x0112
TURNED = range(5, 9)

DRAWING = frozenset(
    {b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS", b"gAMA", b"cHRM", b"sRGB", b"iCCP", b"sBIT", b"pHYs"}
)


@dataclass(frozen=True)
class Picture:
    """Its size is the one that a person sees, once it is turned."""

    content: bytes
    width: int
    height: int


def jpeg(content: bytes) -> Picture:
    kept, size, orientation, drawn = [content[:2]], (0, 0), 1, False
    for marker, part, scan in _parts(content):
        body = part[4:]
        if marker in FRAMES:
            if size != (0, 0):
                raise Refused("unreadable")
            size = _number(body[3:5]), _number(body[1:3])
        if marker == APP1 and body.startswith(b"Exif\0\0"):
            orientation = _orientation(body[6:])
        if _draws(marker, body):
            kept += [part, scan]
        drawn = drawn or marker == SCAN
    if not drawn or 0 in size:
        raise Refused("unreadable")
    if orientation in TURNED:
        size = size[1], size[0]
    if orientation != 1:
        kept.insert(1, _only_the_orientation(orientation))
    return Picture(b"".join([*kept, b"\xff\xd9"]), *size)


def _parts(content: bytes) -> Iterator[tuple[int, bytes, bytes]]:
    """Each marker with its part, and the picture itself after the start of a scan. Stops at the end."""
    at = 2
    while True:
        if content[at : at + 1] != b"\xff":
            raise Refused("unreadable")
        while content[at + 1 : at + 2] == b"\xff":
            at += 1
        marker = _number(content[at + 1 : at + 2])
        if marker == END:
            return
        if marker in WITHOUT_BODY:
            at += 2
            continue
        length = _number(content[at + 2 : at + 4])
        part, scan = content[at : at + 2 + length], b""
        # A part that is cut or too short leads to a place where no part starts.
        at += 2 + length
        if marker == SCAN:
            following = NEXT_PART.search(content, at)
            if following is None:
                raise Refused("unreadable")
            scan, at = content[at : following.start()], following.start()
        yield marker, part, scan


def _draws(marker: int, body: bytes) -> bool:
    """The colours are in three of the parts that belong to applications."""
    if marker == APP0:
        # Longer, it holds a small copy.
        return body.startswith(b"JFIF\0") and len(body) == 14
    if marker == APP2:
        return body.startswith(b"ICC_PROFILE\0")
    if marker == APP14:
        return body.startswith(b"Adobe")
    return marker != COMMENT and marker not in range(APP0, 0xF0)


def _orientation(tiff: bytes) -> int:
    """From 1, straight, to 8. A slice never fails, so a broken part reads as straight."""

    def number(start: int, length: int) -> int:
        return int.from_bytes(tiff[start : start + length], "little" if tiff.startswith(b"II") else "big")

    first = number(4, 4)
    for at in range(first + 2, first + 2 + 12 * min(number(first, 2), 100), 12):
        if number(at, 2) == ORIENTATION:
            found = number(at + 8, 2)
            return found if 1 <= found <= 8 else 1
    return 1


def _only_the_orientation(orientation: int) -> bytes:
    tiff = b"MM" + struct.pack(">HIHHHIHHI", 42, 8, 1, ORIENTATION, 3, 1, orientation, 0, 0)
    body = b"Exif\0\0" + tiff
    return struct.pack(">BBH", 0xFF, APP1, len(body) + 2) + body


def png(content: bytes) -> Picture:
    kept, size, drawn, at = [content[:8]], (0, 0), False, 8
    while True:
        length, name = _number(content[at : at + 4]), content[at + 4 : at + 8]
        part = content[at : at + 12 + length]
        if len(part) != 12 + length or zlib.crc32(part[4:-4]) != _number(part[-4:]):
            raise Refused("unreadable")
        if (at == 8) != (name == b"IHDR"):
            raise Refused("unreadable")
        if name == b"IHDR":
            size = _number(part[8:12]), _number(part[12:16])
        if name in DRAWING:
            kept.append(part)
        drawn = drawn or name == b"IDAT"
        at += len(part)
        if name == b"IEND":
            break
    if not drawn or 0 in size:
        raise Refused("unreadable")
    return Picture(b"".join(kept), *size)


def _number(some: bytes) -> int:
    return int.from_bytes(some, "big")
