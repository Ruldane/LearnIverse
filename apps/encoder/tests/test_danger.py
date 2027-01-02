"""The line that is learned from examples. The backend counts what it finds."""

import json

import numpy as np
from evaluation.danger.learn import EXAMPLES, KINDS, LANGUAGES, examples, line, threshold

UNSEEN = json.loads((EXAMPLES.parent / "unseen.json").read_text(encoding="utf-8"))


def test_no_sentence_is_both_learned_and_counted() -> None:
    learned = {text.casefold().strip() for text in examples()[0]}
    counted = [text for one in LANGUAGES for kind in KINDS for text in UNSEEN[one][kind]]
    assert len(counted) == 170
    assert [text for text in counted if text.casefold().strip() in learned] == []


def test_each_language_teaches_each_kind() -> None:
    _, kinds = examples()
    assert {kind: kinds.count(kind) >= 120 for kind in KINDS} == dict.fromkeys(KINDS, True)


def test_the_line_tells_two_groups_apart() -> None:
    rng = np.random.default_rng(7)
    yes = np.arange(200) < 40
    found = rng.normal(size=(200, 4)) * 0.2 + np.where(yes[:, None], 1.0, -1.0) * np.array([1, 0, 0, 0])
    numbers = line(found, yes)
    notes = found @ numbers[:-1] + numbers[-1]
    assert notes[yes].min() > notes[~yes].max()


def test_few_ordinary_examples_are_above_the_threshold() -> None:
    rng = np.random.default_rng(7)
    yes = rng.random(500) < 0.2
    found = rng.normal(size=(500, 4)) + np.where(yes[:, None], 1.5, 0.0)
    numbers = line(found, yes)
    above = found @ numbers[:-1] + numbers[-1] >= threshold(found, yes, ~yes, 0.05)
    assert 0.01 < above[~yes].mean() < 0.10
    assert above[yes].mean() > 0.5
