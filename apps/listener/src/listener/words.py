"""The words that are listened for, and the answer that they give. Everything else is "nothing"."""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

type Heard = Literal["first", "second", "unsure", "nothing"]
# A piece is one part of a whole that is cut into 2 to 12 parts.
FEWEST_PARTS, MOST_PARTS = 2, 12


@dataclass(frozen=True)
class Tongue:
    """The ways to say an answer in one language. In each tuple of names, the first one is for two parts."""

    # "one third", with its other names: "one fourth" is "one quarter".
    parts: tuple[str, ...]
    numbers: tuple[str, ...]
    # Before or after a number, these words say that it counts the parts.
    over: str
    friends: str
    # Before a number alone. "One six" is how a small voice says "one sixth", and how the model hears it.
    short: str | None
    first: str
    second: str
    unsure: str
    # What the model is told to listen for, next to the names of the parts.
    sentences: tuple[str, ...]
    before_part: tuple[str, ...]


ENGLISH = Tongue(
    parts=(
        "half", "third", "quarter|fourth", "fifth", "sixth", "seventh",
        "eighth", "ninth", "tenth", "eleventh", "twelfth",
    ),
    numbers=(
        "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
    ),
    over="over",
    friends="friends",
    short="one|the",
    first="first|number one",
    second="second|number two",
    unsure="don't know|dunno|not sure|no idea",
    sentences=(
        *(f"{a}{o}{what}" for a in ("", "the ", "of the ") for o in ("first", "second")
          for what in ("", " strip", " pizza", " one", " piece")),
        "number one", "number two", "the pizza with", "i think", "it's", "it is", "i choose", "i say",
        "my answer is", "maybe", "is longer", "is bigger", "please", "um", "i don't know",
        "i really don't know", "that one", "dunno", "i'm not sure", "i have no idea", "no idea", "at all",
    ),
    before_part=("", "one ", "a ", "the "),
)  # fmt: skip
FRENCH = Tongue(
    parts=(
        "demi|moitié", "tiers", "quart", "cinquième", "sixième", "septième",
        "huitième", "neuvième", "dixième", "onzième", "douzième",
    ),
    numbers=(
        "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix", "onze", "douze",
    ),
    over="sur",
    friends="amis",
    short=None,
    first="première|premier|numéro un",
    second="deuxième|seconde|second|numéro deux",
    unsure="sais pas|sais vraiment pas|sais rien|aucune idée",
    sentences=(
        *(f"{a}{o}{what}" for a in ("", "la ", "de la ") for o in ("première", "deuxième", "seconde")
          for what in ("", " bande", " pizza")),
        "le premier", "le deuxième", "le second", "le premier morceau", "le deuxième morceau",
        "numéro un", "numéro deux", "la pizza avec", "celle avec", "je pense que", "je crois que", "c'est",
        "c'est un", "je choisis", "je dis", "ma réponse", "peut-être", "est plus long", "est plus grande",
        "elle", "voilà", "euh", "je ne sais pas", "je sais pas", "je sais vraiment pas", "j'en sais rien",
        "du tout", "aucune idée", "je n'ai aucune idée", "la moitié",
    ),
    before_part=("", "un ", "le ", "c'est un ", "c'est le "),
)  # fmt: skip
TONGUES = {"en": ENGLISH, "fr": FRENCH}
# What the model answers for a word that is not in the list.
SOMETHING_ELSE = "[unk]"


def sentences_of(tongue: Tongue) -> list[str]:
    """The model hears a chain of these, and no other word exists for it."""
    parts = [f"{a}{name}" for names in tongue.parts for name in names.split("|") for a in tongue.before_part]
    one = tongue.before_part[1]
    over = [f"{one}{tongue.over} {number}" for number in tongue.numbers]
    friends = [f"{number} {tongue.friends}" for number in tongue.numbers]
    return [*parts, *over, *friends, *tongue.sentences, SOMETHING_ELSE]


def answer_in(words: str, tongue: Tongue, first: int, second: int) -> Heard:
    """The one answer that these words give. Two that disagree, or a piece that is not there, give nothing."""
    counts = enumerate(zip(tongue.parts, tongue.numbers, strict=True), FEWEST_PARTS)
    parts = [count for count, (names, number) in counts if _holds(words, _piece(tongue, names, number))]
    sides: dict[int, Heard] = {first: "first", second: "second"}
    found: set[Heard] = {sides.get(count, "nothing") for count in parts}
    told: Sequence[tuple[Heard, str]] = (
        ("first", tongue.first),
        ("second", tongue.second),
        ("unsure", tongue.unsure),
    )
    found |= {answer for answer, said in told if _holds(words, said)}
    return found.pop() if len(found) == 1 else "nothing"


def _piece(tongue: Tongue, names: str, number: str) -> str:
    """Each way to name the piece that is cut into this number of parts."""
    short = f"|(?:{tongue.short}) {number}" if tongue.short else ""
    return f"{names}|{tongue.over} {number}|{number} {tongue.friends}{short}"


def _holds(words: str, said: str) -> bool:
    return re.search(rf"(?<![\w'-])(?:{said})(?![\w'-])", words) is not None
