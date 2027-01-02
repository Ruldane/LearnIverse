"""What may be said. The program takes one line for one sentence, and two brackets for an order."""

import re
import unicodedata

# The longest text of a lesson has 400. This is about forty seconds of voice.
MOST_LETTERS = 600
BRACKET = re.compile(r"(?<=[\[\]])(?=[\[\]])")


def words_of(asked: object) -> str:
    """One line, without a sign that the program would obey. `ValueError` when nothing can be said."""
    if not isinstance(asked, str) or len(asked) > MOST_LETTERS or not any(map(str.isalnum, asked)):
        raise ValueError("not words")
    if any(unicodedata.category(letter) == "Cs" for letter in asked):
        # JSON can hold half of a letter. No text can.
        raise ValueError("not words")
    plain = "".join(" " if unicodedata.category(letter) == "Cc" else letter for letter in asked)
    return BRACKET.sub(" ", " ".join(plain.split()))
