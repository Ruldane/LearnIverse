"""Lines of text with their place. Poppler and Tesseract write the same table."""

from dataclasses import dataclass
from typing import Literal

How = Literal["written", "recognised"]
COLUMNS = 12
LINE, WORD = "4", "5"


@dataclass(frozen=True)
class Line:
    """The place goes from 0 to 1, on the page as it is shown.

    `score` is the lowest that Tesseract gives to a word of the line. It does not say how often it is right.
    """

    text: str
    left: float
    top: float
    width: float
    height: float
    how: How
    score: int | None


def lines(table: str, width: float, height: float, how: How) -> list[Line]:
    """In the order of the program. A line without a visible character is not one."""
    found: list[Line] = []
    place: list[float] = []
    words: list[str] = []
    scores: list[float] = []

    def end() -> None:
        text = " ".join(filter(None, map(_clean, words)))
        if text:
            score = round(min(scores)) if how == "recognised" else None
            found.append(Line(text, *_within(place, width, height), how, score))
        words.clear()
        scores.clear()

    for row in table.split("\n")[1:]:
        cells = row.split("\t", COLUMNS - 1)
        if len(cells) != COLUMNS or cells[0] not in (LINE, WORD):
            continue
        if cells[0] == LINE:
            end()
            place = [float(cell) for cell in cells[6:10]]
        else:
            words.append(cells[11])
            scores.append(float(cells[10]))
    end()
    return found


def _clean(word: str) -> str:
    return "".join(character for character in word if character.isprintable()).strip()


def _within(place: list[float], width: float, height: float) -> tuple[float, float, float, float]:
    """A letter can cross the edge of the page. Its place does not."""
    left, top = _share(place[0], width), _share(place[1], height)
    right, bottom = _share(place[0] + place[2], width), _share(place[1] + place[3], height)
    return left, top, round(right - left, 4), round(bottom - top, 4)


def _share(distance: float, whole: float) -> float:
    return round(min(max(distance / whole, 0.0), 1.0), 4)
