"""A page is cut into small passages: they are found better than a whole page. See ADR 0034."""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass

# In tokens of the model. Two or three lines of a book for children.
MOST = 64


@dataclass(frozen=True)
class Passage:
    """Lines `first` to `last` of a page, from 0. A very long line can be in several passages."""

    first: int
    last: int
    text: str


def cut(lines: Sequence[str], size: Callable[[str], int], most: int = MOST) -> list[Passage]:
    """Whole lines together up to `most`, in their order. `size` counts what the model reads."""
    found: list[Passage] = []
    full = 0
    for number, line in enumerate(lines):
        for piece in _pieces(line, size, most):
            more = size(piece)
            if found and full + more <= most:
                found[-1] = Passage(found[-1].first, number, f"{found[-1].text}\n{piece}")
                full += more
            else:
                found.append(Passage(number, number, piece))
                full = more
    return found


def _pieces(line: str, size: Callable[[str], int], most: int) -> Iterator[str]:
    """The line, or parts of it between two words, or parts of a word when one is too long."""
    text = line.strip()
    if not text:
        return
    if size(text) <= most or len(text) == 1:
        yield text
        return
    words = text.split()
    if len(words) == 1:
        middle = len(text) // 2
        yield from _pieces(text[:middle], size, most)
        yield from _pieces(text[middle:], size, most)
        return
    together: list[str] = []
    full = 0
    for word in words:
        more = size(word)
        if together and full + more > most:
            yield from _pieces(" ".join(together), size, most)
            together, full = [], 0
        together.append(word)
        full += more
    if len(together) < len(words):
        yield from _pieces(" ".join(together), size, most)
    else:
        # Each word counts for little and the line for too much: this cannot be cut better.
        yield text
