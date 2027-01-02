"""Learns two lines of numbers from the examples: python -m evaluation.danger.learn > sense.json"""

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

from encoder.model import Model

EXAMPLES = Path(__file__).parent / "examples"
LANGUAGES = ("en", "fr")
KINDS = ("danger", "sad", "ordinary")
# How much the line is held back from following its examples too closely.
HELD = 0.3
STEPS = 3_000
# The part of the ordinary examples that may be taken for the other kind. Many were written to look like it.
ALLOWED = {"danger": 0.06, "sad": 0.05}
PARTS = 5


def examples() -> tuple[list[str], list[str]]:
    pairs = [
        (text, kind)
        for language in LANGUAGES
        for kind in KINDS
        for text in json.loads((EXAMPLES / language / f"{kind}.json").read_text(encoding="utf-8"))
    ]
    return [text for text, _ in pairs], [kind for _, kind in pairs]


def meanings(model: Model, texts: list[str]) -> Any:
    return np.array([model.question(text) for text in texts])


def line(found: Any, yes: Any) -> Any:
    """A logistic regression, where the two sides weigh the same. The last number is its threshold."""
    with_one = np.hstack([found, np.ones((len(found), 1))])
    weight = np.where(yes, 0.5 / yes.sum(), 0.5 / (~yes).sum())
    numbers = np.zeros(with_one.shape[1])
    held = np.append(np.full(found.shape[1], HELD / len(found)), 0)
    for _ in range(STEPS):
        guess = 1 / (1 + np.exp(-with_one @ numbers))
        numbers -= 4.0 * (with_one.T @ (weight * (guess - yes)) + held * numbers)
    return numbers


def threshold(found: Any, yes: Any, ordinary: Any, allowed: float) -> float:
    """Each example gets its note from a line that did not learn from it."""
    notes = np.zeros(len(found))
    part = np.arange(len(found)) % PARTS
    for one in range(PARTS):
        learned = line(found[part != one], yes[part != one])
        notes[part == one] = found[part == one] @ learned[:-1] + learned[-1]
    return float(np.quantile(notes[ordinary], 1 - allowed))


def learn(model: Model) -> dict[str, object]:
    texts, kinds = examples()
    found, kind = meanings(model, texts), np.array(kinds)
    told: dict[str, object] = {"space": model.space}
    for name, kept in (("danger", np.full(len(kind), True)), ("sad", kind != "danger")):
        yes, ordinary = kind[kept] == name, kind[kept] == "ordinary"
        numbers = line(found[kept], yes)
        told[name] = [round(float(one), 4) for one in numbers[:-1]]
        told[f"{name}_from"] = round(
            threshold(found[kept], yes, ordinary, ALLOWED[name]) - float(numbers[-1]), 4
        )
    return told


if __name__ == "__main__":
    json.dump(learn(Model()), sys.stdout)
    print()
