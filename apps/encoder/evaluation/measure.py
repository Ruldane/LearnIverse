"""How many invented pages of school are found by other words: python -m evaluation.measure"""

import json
from dataclasses import dataclass
from pathlib import Path
from statistics import median

import numpy as np

from encoder.model import Model

LANGUAGES = ("en", "fr", "es", "ar")
SCHOOL = Path(__file__).parent / "school"


@dataclass(frozen=True)
class Result:
    """Pages in the same language only. The notes go from -1 to 1."""

    pages: int
    first: int
    first_three: int
    median_right: float
    best_without_answer: float


def measure(model: Model) -> dict[str, Result]:
    return {language: _measure(model, language) for language in LANGUAGES}


def _measure(model: Model, language: str) -> Result:
    school = json.loads((SCHOOL / f"{language}.json").read_text(encoding="utf-8"))
    pairs = school["pages"]
    pages = np.array([model.passage(pair["page"]) for pair in pairs])
    notes = np.array([model.question(pair["question"]) for pair in pairs]) @ pages.T
    nothing = np.array([model.question(question) for question in school["nothing"]]) @ pages.T
    places = [int((line > line[number]).sum()) + 1 for number, line in enumerate(notes)]
    return Result(
        pages=len(pairs),
        first=sum(place == 1 for place in places),
        first_three=sum(place <= 3 for place in places),
        median_right=round(median(notes.diagonal().tolist()), 3),
        best_without_answer=round(float(nothing.max()), 3),
    )


if __name__ == "__main__":
    for language, result in measure(Model()).items():
        print(f"{language}: {result}")
