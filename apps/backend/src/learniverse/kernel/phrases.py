"""Finds a few words, near each other and in their order, in what somebody typed. See ADR 0074."""

import re
import unicodedata
from collections.abc import Sequence

# Each place of a phrase accepts some words. One that ends with `*` accepts all those that begin with it.
type Phrase = tuple[tuple[str, ...], ...]

WRITTEN = re.compile(r"[a-z]+\*?(\|[a-z]+\*?)*( [a-z]+\*?(\|[a-z]+\*?)*)*")
# "he sometimes really hits me": the words that can stand between two places.
MOST_BETWEEN = 2


def phrase(written: str) -> Phrase:
    """`dad|mum hit* me`. Raise `ValueError` for one that could never be found."""
    if not WRITTEN.fullmatch(written):
        raise ValueError(f"not a phrase: {written!r}")
    return tuple(tuple(_once(word) for word in place.split("|")) for place in written.split(" "))


def words_of(text: str) -> list[str]:
    """Without accents, capitals, signs that cannot be seen, and double letters, that children forget."""
    plain = unicodedata.normalize("NFKD", text.casefold().replace("\u0153", "oe"))
    kept = "".join(sign for sign in plain if unicodedata.category(sign) not in ("Mn", "Cf"))
    return [_once(word) for word in re.findall(r"[a-z]+", kept)]


def says(text: str, wanted: Phrase) -> bool:
    words = words_of(text)
    return any(_from(words, start, wanted) for start in range(len(words)))


def _from(words: Sequence[str], start: int, wanted: Phrase) -> bool:
    if start >= len(words) or not _is(words[start], wanted[0]):
        return False
    after = range(start + 1, start + 2 + MOST_BETWEEN)
    return len(wanted) == 1 or any(_from(words, place, wanted[1:]) for place in after)


def _is(word: str, accepted: Sequence[str]) -> bool:
    return any(word.startswith(one[:-1]) if one.endswith("*") else word == one for one in accepted)


def _once(word: str) -> str:
    return re.sub(r"(.)\1+", r"\1", word)
