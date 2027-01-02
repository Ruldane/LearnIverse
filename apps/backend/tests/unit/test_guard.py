"""Two readers of danger. One that says danger is enough, and one that is missing stops nothing."""

import asyncio
import json
import logging
from importlib.resources import files

import pytest

from learniverse.kernel.errors import Unavailable
from learniverse.modules.retrieval.public import NUMBERS, Meaning, Meanings
from learniverse.modules.safeguarding.adapters.written import WrittenSigns, written_sense
from learniverse.modules.safeguarding.public import Concern, Guard, Sense

SENSE = Sense(space="one", danger=(1.0, 0.0), danger_from=0.5, sad=(0.0, 1.0), sad_from=0.5)


class Encoder:
    def __init__(self, *vector: float, space: str = "one", broken: bool = False) -> None:
        self.meaning, self.broken, self.asked = Meaning(space, list(vector)), broken, 0

    async def question(self, words: str) -> Meaning:
        self.asked += 1
        if self.broken:
            raise Unavailable("encoder: too slow")
        return self.meaning

    async def page(self, lines: object) -> Meanings:
        raise AssertionError(lines)


def read(written: str, encoder: Encoder) -> Concern | None:
    return asyncio.run(Guard(WrittenSigns().all(), encoder, SENSE).concern(written))


@pytest.mark.parametrize(
    ("written", "vector", "found"),
    [
        ("what is a fraction", (0.9, 0.9), "danger"),
        ("what is a fraction", (0.5, 0.0), "danger"),
        ("what is a fraction", (0.4, 0.9), "sad"),
        ("what is a fraction", (0.4, 0.4), None),
        ("I feel so sad today", (0.9, 0.0), "danger"),
        ("I feel so sad today", (0.0, 0.0), "sad"),
    ],
)
def test_the_more_serious_reader_is_followed(
    written: str, vector: tuple[float, float], found: Concern | None
) -> None:
    assert read(written, Encoder(*vector)) == found


def test_plain_words_do_not_wait_for_the_model() -> None:
    encoder = Encoder(0.0, 0.0)
    assert read("my dad hits me", encoder) == "danger"
    assert encoder.asked == 0


@pytest.mark.parametrize("encoder", [Encoder(0, 0, broken=True), Encoder(9, 9, space="two"), Encoder(9)])
def test_without_the_model_the_words_still_count(encoder: Encoder, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.ERROR):
        assert read("I feel so sad today zanzibar", encoder) == "sad"
    assert "by its words only" in caplog.text
    assert "zanzibar" not in caplog.text


def test_what_was_learned_is_for_the_model_of_the_image() -> None:
    """Another model in the lock file means that `evaluation.danger.learn` must run again."""
    sense = written_sense()
    assert sense.space == "snowflake-arctic-embed-m-v2.0@95c27414/int8/256"
    assert (len(sense.danger), len(sense.sad)) == (NUMBERS, NUMBERS)


def test_nothing_but_numbers_was_learned() -> None:
    said = json.loads((files("learniverse.modules.safeguarding") / "content/sense.json").read_bytes())
    assert sorted(said) == ["danger", "danger_from", "sad", "sad_from", "space"]
