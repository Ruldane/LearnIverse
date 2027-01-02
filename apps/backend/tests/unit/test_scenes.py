"""The written conversations of the studio. Nobody is marked, so nothing in them says "right" or "wrong"."""

import re
from typing import get_args

import pytest

from learniverse.kernel.language import Language
from learniverse.modules.labs.adapters.written import WrittenScenes
from learniverse.modules.labs.public import LINES, TURNS, Scene, lines_at

LANGUAGES: tuple[Language, ...] = get_args(Language)


def scenes(language: Language) -> list[Scene]:
    return WrittenScenes().all(language)


def written(scene: Scene) -> list[str]:
    lines = [line for turn in scene.turns for line in turn.lines]
    return [
        scene.title, scene.plays, scene.goal, *(turn.says for turn in scene.turns),
        *(text for line in lines for text in (line.text, line.note, line.reply)),
    ]  # fmt: skip


@pytest.mark.parametrize("language", LANGUAGES)
def test_each_language_has_the_same_conversations(language: Language) -> None:
    found = scenes(language)
    assert [scene.id for scene in found] == ["library", "class", "game"]
    for scene in found:
        assert len(scene.turns) == TURNS
        assert all(len(turn.lines) == LINES for turn in scene.turns)
        assert all(text.strip() == text and text for text in written(scene))


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_line_fits_in_what_the_listener_takes(language: Language) -> None:
    """120 letters: `MOST_LETTERS` in `apps/listener/src/listener/lines.py`."""
    for scene in scenes(language):
        for turn in scene.turns:
            texts = [line.text for line in turn.lines]
            assert max(map(len, texts)) <= 120
            # Two lines with the same words could not be told apart.
            words = [set(re.findall(r"[\w'’-]+", text.lower())) for text in texts]  # noqa: RUF001
            for one, other in ((0, 1), (0, 2), (1, 2)):
                shared = len(words[one] & words[other]) / min(len(words[one]), len(words[other]))
                assert shared < 0.7, texts


@pytest.mark.parametrize("language", LANGUAGES)
def test_nobody_is_judged(language: Language) -> None:
    judging = (
        r"\b(well done|bravo|wrong|right|correct|mistake|better line|best|shy|brave|polite|rude|you feel|"
        r"faux|fausse|juste|erreur|meilleur\w*|timide|courag\w*|poli\w*|tu te sens)\b"
    )
    for scene in scenes(language):
        for turn in scene.turns:
            for line in turn.lines:
                assert not re.search(judging, line.note, re.IGNORECASE), line.note


def test_a_french_sign_never_begins_a_line() -> None:
    for scene in scenes("fr"):
        for text in written(scene):
            assert not re.search(r" [?!:;»]|[^\s\d\u00a0][?!;]|« ", text), text


def test_the_three_lines_of_one_passage() -> None:
    there = WrittenScenes()
    assert lines_at(there.all("en"), "library", 1)[1] == "Where is the volcano shelf?"
    assert lines_at(there.all("fr"), "game", 3)[2].startswith("Oui, je les connais.")
    assert (
        len({lines_at(there.all("en"), scene.id, turn) for scene in there.all("en") for turn in (1, 2, 3)})
        == 9
    )
