"""One of the three written lines of a conversation, or nothing."""

import json
import logging
from urllib.parse import urlencode

import pytest
from listener.ear import Ear
from listener.lines import line_in, words_of
from listener.server import MOST_BYTES
from tests.conftest import Client, serving, sound

LIBRARY = (
    "Hello, I am looking for a book about volcanoes.",
    "Where is the volcano shelf?",
    "I need some help, please.",
)
BOOKS = (
    "The one with many pictures, please.",
    "I don\u2019t know. Can you show me both?",
    "Which one is easier to read?",
)
LIVRES = (
    "Celui avec beaucoup d\u2019images, s\u2019il vous plaît.",
    "Je ne sais pas. Vous pouvez me montrer les deux\xa0?",
    "Lequel est le plus facile à lire\xa0?",
)


def asked(lines: tuple[str, ...] = LIBRARY, language: str = "en", **more: str) -> str:
    return "/line?" + urlencode([("language", language), *(("line", line) for line in lines), *more.items()])


@pytest.mark.parametrize(
    ("words", "heard"),
    [
        ("where is the volcano shelf", "second"),
        ("the volcano shelf", "second"),
        ("where [unk] the volcano shelf", "second"),
        ("hello i am looking for a book", "first"),
        ("i need help please", "third"),
        # Less than half of a line, words in another order, and nothing.
        ("a book", "nothing"),
        ("where [unk] shelf", "nothing"),
        ("shelf volcano the is where", "nothing"),
        ("[unk]", "nothing"),
        ("", "nothing"),
    ],
)
def test_most_of_a_line_is_enough(words: str, heard: str) -> None:
    assert line_in(words, LIBRARY) == heard


def test_two_lines_that_are_heard_alike_are_nothing() -> None:
    lines = ("Can I play now?", "Can I play later?", "Goodbye.")
    assert line_in("can i play", lines) == "nothing"
    assert line_in("can i play later", lines) == "nothing"
    assert line_in("goodbye", lines) == "third"


def test_the_signs_of_a_printed_page_change_nothing() -> None:
    assert line_in("je ne sais pas vous pouvez me montrer", LIVRES) == "second"
    assert line_in("celui avec beaucoup d'images s'il vous plaît", LIVRES) == "first"
    assert words_of(BOOKS[1]) == ["i", "don't", "know", "can", "you", "show", "me", "both"]


@pytest.mark.parametrize(
    ("language", "lines", "name", "heard"),
    [
        ("en", LIBRARY, "en-shelf", "second"),
        # "Please" was not said.
        ("en", BOOKS, "en-pictures", "first"),
        ("fr", LIVRES, "fr-montrer", "second"),
        # The same sound, where it is none of the lines.
        ("en", BOOKS, "en-shelf", "nothing"),
        ("en", LIBRARY, "en-foot", "nothing"),
        ("fr", LIVRES, "fr-jouer", "nothing"),
    ],
)
def test_it_gives_back_which_line_and_nothing_else(
    client: Client, language: str, lines: tuple[str, ...], name: str, heard: str
) -> None:
    assert client.ask(asked(lines, language), sound(name)) == (200, {"heard": heard})


@pytest.mark.parametrize(
    "path",
    [
        "/line",
        "/line?language=en",
        asked(LIBRARY[:2]),
        asked((*LIBRARY, "One more.")),
        asked(language="es"),
        asked(("", *LIBRARY[1:])),
        asked((" ?! ", *LIBRARY[1:])),
        asked(("hello " * 40, *LIBRARY[1:])),
        asked(first="3"),
        asked() + "&language=en",
        # A word that the model never learned would never be heard.
        asked(("Where is the glorptang?", *LIBRARY[1:])),
        asked(("[unk]", *LIBRARY[1:])),
    ],
)
def test_what_is_badly_asked_is_refused(client: Client, path: str) -> None:
    assert client.ask(path, sound("en-shelf")) == (422, {"code": "invalid"})


def test_a_line_can_be_longer_than_an_answer(client: Client) -> None:
    answer = "/answer?language=en&first=3&second=6"
    assert client.ask(answer, bytes(MOST_BYTES["/answer"] + 2)) == (413, {"code": "too_large"})
    assert client.ask(asked(), bytes(MOST_BYTES["/answer"] + 2)) == (200, {"heard": "nothing"})
    assert client.ask(asked(), bytes(MOST_BYTES["/line"] + 2)) == (413, {"code": "too_large"})
    assert MOST_BYTES["/line"] == 12 * 32_000


def test_no_line_is_written_in_a_log(
    ears: dict[str, Ear], client: Client, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.DEBUG), serving(ears) as other:
        assert other.ask(asked(), sound("en-shelf"))[0] == 200
        assert other.ask(asked(("Where is the glorptang?", *LIBRARY[1:])), sound("en-shelf"))[0] == 422
    assert "en, " in caplog.text
    for said in ("volcano", "glorptang", "second", "line"):
        assert said not in caplog.text, json.dumps(caplog.text)
