"""The usual questions on the lesson, and the answers that we wrote."""

import re
from typing import get_args

import pytest

from learniverse.kernel.language import Language
from learniverse.modules.lessons.adapters.usual_questions import WrittenUsualQuestions
from learniverse.modules.lessons.public import answer_to

LANGUAGES: tuple[Language, ...] = get_args(Language)
USUAL = WrittenUsualQuestions()

ASKED = {
    "en": {
        "the-answer": ["what is the answer", "tell me the answer pls", "give me the anwser"],
        "bottom-number": ["what does the bottom number mean", "what is a denominator"],
        "top-number": ["what is the top number for", "whats a numerator"],
        "more-parts": [
            "why is 1/3 bigger than 1/6",
            "why does the bigger number make a smaller part",
            "but 6 is more than 3",
        ],
        "compare": ["how do I know which one is bigger", "how can i compare them"],
        "equal-parts": ["do the parts have to be equal", "what if the parts are not the same"],
        "same-size": ["what if one pizza is bigger", "why are the strips the same length"],
        "fraction": ["what is a fraction", "what does one third mean"],
        "useful": ["why do i have to learn this", "what are fractions used for"],
        "stuck": ["i dont understand", "I don't get it", "im lost"],
    },
    "fr": {
        "the-answer": ["c'est quoi la réponse", "donne moi la reponse stp"],
        "bottom-number": ["ça veut dire quoi le nombre du bas", "c'est quoi un dénominateur"],
        "top-number": ["a quoi sert le chiffre du haut", "c quoi un numerateur"],
        "more-parts": ["pourquoi un tiers est plus grand qu'un sixième", "mais 6 est plus grand que 3"],
        "compare": ["comment savoir laquelle est la plus grande", "comment on compare"],
        "equal-parts": ["est ce que les parts doivent être égales", "et si les parts sont pas pareilles"],
        "same-size": ["et si une pizza est plus grande que l'autre",
            "pourquoi les bandes ont la même longueur"],
        "fraction": ["c'est quoi une fraction", "ça veut dire quoi un tiers"],
        "useful": ["à quoi ça sert les fractions", "pourquoi on apprend ça"],
        "stuck": ["j'ai pas compris", "je comprends rien", "je suis perdu"],
    },
}  # fmt: skip


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_usual_questions_find_their_answer(language: Language) -> None:
    found = {
        asked: getattr(answer_to(USUAL.all(language), asked), "name", None)
        for name in ASKED[language]
        for asked in ASKED[language][name]
    }
    assert found == {asked: name for name, all_of in ASKED[language].items() for asked in all_of}


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("asked", ["", "quel temps fait-il demain", "who won the match", "12"])
def test_another_question_has_no_answer(language: Language, asked: str) -> None:
    assert answer_to(USUAL.all(language), asked) is None


def test_both_languages_have_the_same_answers() -> None:
    assert [one.name for one in USUAL.all("en")] == [one.name for one in USUAL.all("fr")]
    assert {one.name for one in USUAL.all("en")} == set(ASKED["en"]) == set(ASKED["fr"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_an_answer_shows_no_number_of_a_question(language: Language) -> None:
    """A child copies what they read: the answer to the question of the lesson is never here."""
    for one in USUAL.all(language):
        assert not re.search(r"\d", one.text)
        assert 20 <= len(one.text) <= 260
