"""The real models, with sentences that our own voices said."""

import subprocess
import sys

import pytest
from listener.ear import Ear
from listener.words import TONGUES, sentences_of
from tests.conftest import sound

SECOND = b"\0\0" * 16_000


@pytest.mark.parametrize(
    ("name", "first", "second", "heard"),
    [
        ("en-third", 3, 6, "first"),
        ("en-third", 6, 3, "second"),
        ("en-third", 4, 6, "nothing"),
        ("en-second-pizza", 3, 6, "second"),
        ("en-unsure", 3, 6, "unsure"),
        ("en-game", 3, 6, "nothing"),
        ("fr-tiers", 3, 6, "first"),
        ("fr-tiers", 6, 3, "second"),
        ("fr-deuxieme-bande", 3, 6, "second"),
        ("fr-sais-pas", 3, 6, "unsure"),
        ("fr-jouer", 3, 6, "nothing"),
    ],
)
def test_it_finds_the_answer(ears: dict[str, Ear], name: str, first: int, second: int, heard: str) -> None:
    assert ears[name[:2]].hear(sound(name), first, second) == heard


@pytest.mark.parametrize("before", [0, 3])
@pytest.mark.parametrize("after", [0, 4])
def test_a_child_takes_their_time(ears: dict[str, Ear], before: int, after: int) -> None:
    """A silence does not end the answer, and does not hide it."""
    long = SECOND * before + sound("en-third") + SECOND * after
    assert ears["en"].hear(long, 3, 6) == "first"


def test_silence_is_nothing(ears: dict[str, Ear]) -> None:
    for language in ("en", "fr"):
        assert ears[language].hear(SECOND * 3, 3, 6) == "nothing"


@pytest.mark.parametrize("name", ["en-foot", "en-dragon"])
def test_another_sentence_is_not_bent_into_an_answer(ears: dict[str, Ear], name: str) -> None:
    """ "My foot hurts" becomes "the first one" for a model that has no way to hear something else."""
    assert ears["en"].hear(sound(name), 3, 6) == "nothing"


def test_one_child_leaves_nothing_to_the_next(ears: dict[str, Ear]) -> None:
    assert ears["en"].hear(sound("en-third"), 3, 6) == "first"
    assert ears["en"].hear(SECOND, 3, 6) == "nothing"
    assert ears["en"].hear(sound("en-unsure"), 3, 6) == "unsure"


@pytest.mark.parametrize("language", ["en", "fr"])
def test_the_model_knows_every_word_of_the_list(language: str) -> None:
    """A word that it does not know is ignored, with one line on its output that nobody would read."""
    program = f"""
import vosk
from listener import ear
ear.sentences_of = lambda tongue, real=ear.sentences_of: [*real(tongue), "blorptangle"]
vosk.SetLogLevel(0)
ear.Ear({language!r}).hear(bytes(3200), 2, 3)
"""
    done = subprocess.run([sys.executable, "-c", program], capture_output=True, text=True, check=True)
    missing = [line for line in done.stderr.splitlines() if "missing in vocabulary" in line]
    assert len(missing) == 1, missing
    assert "blorptangle" in missing[0]
    assert len(sentences_of(TONGUES[language])) > 80
