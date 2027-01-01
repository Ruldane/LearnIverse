"""Small pictures made by hand, with what a telephone hides inside them. Nobody took them."""

import struct
import zlib

HOME = b"48.8584N 2.2945E"
PDF = b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\nstartxref\n9\n%%EOF\n"


def part(marker: int, body: bytes) -> bytes:
    return struct.pack(">BBH", 0xFF, marker, len(body) + 2) + body


def exif(orientation: int = 6, order: str = ">") -> bytes:
    """The way up of the picture, then where it was taken."""
    first = b"MM" if order == ">" else b"II"
    tiff = first + struct.pack(f"{order}HIH", 42, 8, 2)
    tiff += struct.pack(f"{order}HHIHH", 0x0112, 3, 1, orientation, 0)
    tiff += struct.pack(f"{order}HHII", 0x8825, 2, len(HOME), 38) + struct.pack(f"{order}I", 0)
    return part(0xE1, b"Exif\0\0" + tiff + HOME)


def jpeg(width: int = 40, height: int = 30, *extra: bytes, after: bytes = b"") -> bytes:
    """Two scans, like a progressive photo, with bytes in them that look like the end."""
    frame = part(0xC2, struct.pack(">BHHB", 8, height, width, 1) + b"\x01\x11\x00")
    scan = part(0xDA, b"\x01\x01\x00\x00\x3f\x00") + b"\x12\xff\x00\xd9\xff\xd0\x34"
    return b"\xff\xd8" + b"".join(extra) + part(0xDB, bytes(65)) + frame + scan + scan + b"\xff\xd9" + after


def chunk(name: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + name + body + struct.pack(">I", zlib.crc32(name + body))


def png(width: int = 40, height: int = 30, *extra: bytes, after: bytes = b"") -> bytes:
    header = chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
    lines = zlib.compress(bytes((min(width, 99) + 1) * min(height, 99)))
    body = b"".join(extra) + chunk(b"IDAT", lines) + chunk(b"IEND", b"")
    return b"\x89PNG\r\n\x1a\n" + header + body + after
