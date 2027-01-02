"""Numbers and formulas on one line of plain text. What is not understood is never guessed: 34 is not 3/4."""

import re

RAISED = str.maketrans("0123456789+-\u2212=()n", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁼⁽⁾ⁿ")
LOWERED = str.maketrans("0123456789+-\u2212=()n", "₀₁₂₃₄₅₆₇₈₉₊₋₋₌₍₎ₙ")
MISSING = "[…]"
WORDS = ("mi", "mn", "mo", "mtext", "ms")
ROWS = ("math", "semantics", "mrow", "mstyle", "mpadded")
UNSEEN = ("mphantom", "annotation", "annotation-xml")
# Times, and plus between a whole number and a fraction: signs that a page holds and does not show.
HELD = {"\N{INVISIBLE TIMES}": "·", "\N{INVISIBLE PLUS}": " ", "\N{FUNCTION APPLICATION}": ""}
# 1er, 2nd: letters that are written small, and raise nothing.
ORDINALS = ("er", "re", "ère", "ers", "nd", "nde", "rd", "th", "st", "ème", "eme", "es", "me", "lle")


def raised(text: str) -> str:
    return _small(text, RAISED, "^")


def lowered(text: str) -> str:
    return _small(text, LOWERED, "_")


def _small(text: str, letters: dict[int, int], sign: str) -> str:
    return text.translate(letters) if all(ord(letter) in letters for letter in text) else f"{sign}({text})"


def over(above: str, below: str) -> str:
    return f"{_whole(above)}/{_whole(below)}"


def _whole(text: str) -> str:
    """In brackets when something else could stick to a part of it."""
    return text if re.fullmatch(r"[\w.,]+|\([^()]*\)", text) else f"({text})"


def beside(before: str, number: str) -> str:
    """A space between a whole number and the fraction after it: 1 1/2, and not 11/2."""
    return f" {number}" if before[-1:].isdigit() and number[:1].isdigit() and "/" in number else number


def after(before: str, small: str) -> str:
    """A raised text of a sentence, from what stands before it."""
    last = before.rstrip()[-1:]
    if small.startswith("[") and small.endswith("]"):
        return ""
    ordinal = small in ORDINALS or (small == "e" and last in "0123456789IVXLCDM")
    return small if not last or ordinal else raised(small)


def put(tag: str, parts: list[str | None]) -> str | None:
    """One element of MathML, from its parts. None when it is not understood."""
    if tag in UNSEEN:
        return ""
    known = [part for part in parts if part is not None]
    if len(known) != len(parts):
        return None
    if tag in WORDS:
        return "".join(HELD.get(letter, letter) for letter in "".join(known))
    if tag == "mspace":
        return " "
    return _row(tag, known) if tag in (*ROWS, "msqrt") else _pair(tag, known)


def _row(tag: str, parts: list[str]) -> str:
    row = ""
    for part in parts:
        row += beside(row, part)
    return f"√({row})" if tag == "msqrt" else row


def _pair(tag: str, parts: list[str]) -> str | None:
    if tag == "msubsup" and len(parts) == 3 and all(parts):
        return _whole(parts[0]) + lowered(parts[1]) + raised(parts[2])
    if len(parts) != 2 or not all(parts):
        return None
    first, second = parts
    match tag:
        case "mfrac":
            return over(first, second)
        case "msup":
            return _whole(first) + raised(second)
        case "msub":
            return _whole(first) + lowered(second)
    return None
