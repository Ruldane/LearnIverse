"""Which written line of a conversation was said. It is found by its words, and the words go no further."""

import re
from collections.abc import Sequence
from typing import Literal

type Line = Literal["first", "second", "third", "nothing"]
PLACES: tuple[Line, ...] = ("first", "second", "third")
# A line is one or two short sentences.
MOST_LETTERS = 120
# At least half of a line, and clearly more of it than of the two others. Measured: see ADR 0073.
ENOUGH, CLEARLY = 0.5, 0.3
WORD = re.compile(r"[\w'-]+")


def words_of(line: str) -> list[str]:
    """As the model writes them."""
    return WORD.findall(line.lower().replace("\u2019", "'"))


def line_in(heard: str, lines: Sequence[str]) -> Line:
    """The one line that these words come from."""
    said = heard.split()
    shares = [_in_order(said, words) / len(words) for words in map(words_of, lines)]
    best, next_best = sorted(shares, reverse=True)[:2]
    if best < ENOUGH or best - next_best < CLEARLY:
        return "nothing"
    return PLACES[shares.index(best)]


def _in_order(said: Sequence[str], words: Sequence[str]) -> int:
    """How many words of the line were said, in the order of the line."""
    most = [0] * (len(words) + 1)
    for one in said:
        before = most[:]
        for place, word in enumerate(words, 1):
            most[place] = before[place - 1] + 1 if one == word else max(before[place], most[place - 1])
    return most[-1]
