"""The text of a web page, on sheets: it has no page of its own, and nobody reads 300 lines at once."""

from collections.abc import Iterator

from learniverse.modules.ingest.domain.readings import MOST_PAGES, CannotRead, Line, Opened

# Two sheets fit in what can leave at once for a lesson.
SHEET_BYTES = 1_450
ENDS = (". ", "! ", "? ", "… ", "\u3002", "\uff01", "\uff1f")


def laid_out(content: bytes) -> Opened:
    """Every line, in order. Raise `CannotRead` when there are too many: a text is never cut in silence."""
    sheets: list[list[str]] = []
    size = SHEET_BYTES
    for line in content.decode().split("\n"):
        for piece in _pieces(line):
            # One more, for the end of the line.
            long = len(piece.encode()) + 1
            if size + long - 1 > SHEET_BYTES:
                if len(sheets) == MOST_PAGES:
                    raise CannotRead("too_many_pages")
                sheets.append([])
                size = 0
            sheets[-1].append(piece)
            size += long
    return Opened([_placed(sheet) for sheet in sheets], [None] * len(sheets))


def _pieces(line: str) -> Iterator[str]:
    """A paragraph is whole, unless it is longer than a sheet."""
    while len(line.encode()) > SHEET_BYTES:
        first = line[:SHEET_BYTES].encode()[:SHEET_BYTES].decode(errors="ignore")
        ends = [first.rfind(mark) + 1 for mark in ENDS if mark in first]
        end = max(ends) if ends else first.rfind(" ")
        end = end if end > 0 else len(first)
        yield line[:end]
        line = line[end:].lstrip()
    yield line


def _placed(lines: list[str]) -> list[Line]:
    """One under the other. There is no picture, so these places are only an order."""
    high = round(1 / len(lines), 4)
    return [
        Line(text, 0.0, round(at / len(lines), 4), 1.0, high, "written", None)
        for at, text in enumerate(lines)
    ]
