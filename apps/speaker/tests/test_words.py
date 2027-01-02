"""What the program receives is one line of words, whatever was asked."""

import pytest

from speaker.words import MOST_LETTERS, words_of


@pytest.mark.parametrize(
    ("asked", "said"),
    [
        ("Une part.", "Une part."),
        ("  Une\n part.\r\nDeux\u2028parts.\t", "Une part. Deux parts."),
        # Two brackets would be an order: sounds to make, and not words to read.
        ("Say [[ həloʊ ]] now", "Say [ [ həloʊ ] ] now"),
        ("[[[a]]]", "[ [ [a] ] ]"),
        ("a\x00b\x1bc\x07", "a b c"),
        ("-m other", "-m other"),
        ("½", "½"),
        ("a" * MOST_LETTERS, "a" * MOST_LETTERS),
    ],
)
def test_one_line_of_words(asked: str, said: str) -> None:
    assert words_of(asked) == said


@pytest.mark.parametrize(
    "asked", [None, 4, ["a"], "", " \n", "…", "? !", "\ud83c", "a\ud83c", "a" * (MOST_LETTERS + 1)]
)
def test_what_cannot_be_said_is_refused(asked: object) -> None:
    with pytest.raises(ValueError, match=r"^not words$"):
        words_of(asked)
