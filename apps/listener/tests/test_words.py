"""From words to one of four answers, without a sound."""

import pytest
from listener.words import ENGLISH, FRENCH, TONGUES, answer_in, sentences_of


@pytest.mark.parametrize(
    ("words", "heard"),
    [
        ("one third", "first"),
        ("i think it's one third", "first"),
        ("the third", "first"),
        ("one over three", "first"),
        ("the pizza with three friends", "first"),
        ("one three", "first"),
        ("the first one", "first"),
        ("number one", "first"),
        ("one third of the first strip", "first"),
        ("one fourth", "second"),
        ("one quarter", "second"),
        ("the second pizza four friends", "second"),
        ("i don't know that one", "unsure"),
        ("dunno", "unsure"),
    ],
)
def test_the_ways_to_say_an_answer_in_english(words: str, heard: str) -> None:
    assert answer_in(words, ENGLISH, 3, 4) == heard


@pytest.mark.parametrize(
    ("words", "heard"),
    [
        ("un demi", "first"),
        ("la moitié", "first"),
        ("un sur deux", "first"),
        ("la première bande", "first"),
        ("le premier morceau", "first"),
        ("numéro un", "first"),
        ("c'est un douzième", "second"),
        ("la seconde", "second"),
        ("la deuxième pizza douze amis", "second"),
        ("euh je sais pas", "unsure"),
        ("aucune idée", "unsure"),
    ],
)
def test_the_ways_to_say_an_answer_in_french(words: str, heard: str) -> None:
    assert answer_in(words, FRENCH, 2, 12) == heard


@pytest.mark.parametrize(
    "words",
    [
        "",
        "[unk]",
        "one",
        "three",
        "one fifth",
        "one third or one quarter",
        "the first one i don't know",
        # The piece says one thing, its place says the other.
        "one third of the second strip",
        "one third five friends",
        "seventhird",
        "one two friends",
    ],
)
def test_everything_else_is_nothing(words: str) -> None:
    assert answer_in(words, ENGLISH, 3, 4) == "nothing"


def test_a_number_of_friends_is_not_a_piece_that_was_cut_short() -> None:
    assert answer_in("the three friends", ENGLISH, 3, 4) == "first"
    assert answer_in("un trois", FRENCH, 3, 4) == "nothing"


@pytest.mark.parametrize("language", ["en", "fr"])
def test_each_piece_can_be_said_in_each_way_that_is_listened_for(language: str) -> None:
    tongue = TONGUES[language]
    listened = sentences_of(tongue)
    assert len(tongue.parts) == len(tongue.numbers) == 11
    for count, (names, number) in enumerate(zip(tongue.parts, tongue.numbers, strict=True), 2):
        other = 2 if count == 12 else count + 1
        ways = [said for said in listened if {*said.split()} & {*names.split("|"), number}]
        assert len(ways) >= 3
        assert [(said, answer_in(said, tongue, other, count)) for said in ways] == [
            (said, "second") for said in ways
        ]
