"""What a model may write for a lesson, and the lesson that code makes of it."""

import random
from collections.abc import Callable
from itertools import combinations, cycle

import pytest
from pydantic import ValidationError

from learniverse.modules.assessment.public import Answer, Observation, observe
from learniverse.modules.labs.public import longer_part
from learniverse.modules.lessons.public import UNIT_FRACTIONS, BadDraft, LessonDraft, checked
from learniverse.modules.tutoring.application.lessons import place_after

GIVEN = ("ev_1", "ev_2")
IDEA = "Plus tu fais de parts égales, plus chaque part est petite."
PAIRS = [(3, 6), (4, 8), (7, 9), (2, 5), (4, 10), (4, 6), (3, 8), (2, 10)]


def pair(one: int, other: int) -> dict[str, int]:
    return {"one": one, "other": other}


def draft(**over: object) -> LessonDraft:
    said = {
        "version": "lesson.v1",
        "objective": "Dire quelle part est la plus grande.",
        "explanations": [{"text": IDEA, "evidence": ["ev_1"]}],
        "example": pair(5, 11),
        "strips": [pair(*one) for one in PAIRS[:5]],
        "pizzas": [pair(*one) for one in PAIRS[5:]],
    }
    return LessonDraft.model_validate({**said, **over})


def explained(text: str, *evidence: str) -> LessonDraft:
    return draft(explanations=[{"text": text, "evidence": list(evidence or ["ev_1"])}])


def wrong(asked: LessonDraft) -> list[str]:
    with pytest.raises(BadDraft) as refusal:
        checked(asked, GIVEN)
    return refusal.value.wrong


def test_a_draft_becomes_a_lesson() -> None:
    lesson = checked(draft(), GIVEN)
    assert lesson.objective == "Dire quelle part est la plus grande."
    assert [(one.text, one.evidence) for one in lesson.explanations] == [(IDEA, ("ev_1",))]
    assert lesson.example == (5, 11)
    asked = [(one.scene, {one.first, one.second}) for part in lesson.parts for one in part.questions]
    assert asked == [("strips", set(one)) for one in PAIRS[:5]] + [("pizzas", set(one)) for one in PAIRS[5:]]


def test_the_side_of_each_answer_is_the_one_of_the_written_lesson() -> None:
    """Whatever the order in which the model wrote the two numbers."""

    def sides(parts: object) -> list[object]:
        assert isinstance(parts, tuple)
        return [(p.in_a_row, [longer_part(q.first, q.second) for q in p.questions]) for p in parts]

    turned = draft(
        strips=[pair(other, one) for one, other in PAIRS[:5]],
        pizzas=[pair(other, one) for one, other in PAIRS[5:]],
    )
    for asked in (draft(), turned):
        assert sides(checked(asked, GIVEN).parts) == sides(UNIT_FRACTIONS)


@pytest.mark.parametrize("seed", range(20))
def test_pressing_without_thinking_never_succeeds(seed: int) -> None:
    some = random.Random(seed).sample(list(combinations(range(2, 13), 2)), 9)
    lesson = checked(
        draft(
            explanations=[{"text": "Regarde bien la bande.", "evidence": ["ev_1"]}],
            example=pair(*some[8]),
            strips=[pair(*one) for one in some[:5]],
            pizzas=[pair(*one) for one in some[5:8]],
        ),
        GIVEN,
    )

    def reaches(press: Callable[[int, int], Answer]) -> bool:
        observed: list[Observation] = []
        while question := (place := place_after(lesson.parts, observed)).question:
            right = longer_part(question.first, question.second)
            answer = press(question.first, question.second)
            observed.append(observe(answer, right, helped=place.helped))
        return place.reached

    assert reaches(longer_part)
    assert not reaches(lambda _, __: "first")
    assert not reaches(lambda _, __: "second")
    for order in (("first", "second"), ("second", "first")):
        buttons = cycle(order)
        assert not reaches(lambda _, __, buttons=buttons: next(buttons))  # type: ignore[misc]


@pytest.mark.parametrize(
    "over",
    [
        {"version": "lesson.v2"},
        {"answer": "first"},
        {"objective": ""},
        {"objective": "a" * 161},
        {"explanations": []},
        {"explanations": [{"text": IDEA, "evidence": ["ev_1"]}] * 4},
        {"explanations": [{"text": IDEA, "evidence": []}]},
        {"explanations": [{"text": "a" * 401, "evidence": ["ev_1"]}]},
        {"example": pair(1, 4)},
        {"example": pair(4, 13)},
        {"example": {"one": "3", "other": 4}},
        {"example": {"one": True, "other": 4}},
        {"strips": [pair(*one) for one in PAIRS[:4]]},
        {"strips": [pair(*one) for one in PAIRS[:6]]},
        {"pizzas": [pair(*one) for one in PAIRS[:2]]},
        {"pizzas": [{**pair(2, 3), "right": "one"}] * 3},
    ],
)
def test_nothing_else_has_a_place(over: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        draft(**over)


def test_two_equal_numbers_are_not_a_question() -> None:
    assert wrong(draft(example=pair(4, 4))) == ["example: same_numbers"]
    strips = [pair(*one) for one in PAIRS[:4]]
    assert wrong(draft(strips=[*strips, pair(6, 6)])) == ["strips.4: same_numbers"]


def test_a_pair_is_used_once_whatever_its_order() -> None:
    """The example is solved, so its pair would be an answer."""
    assert wrong(draft(example=pair(6, 3))) == ["strips.0: pair_used_twice"]
    pizzas = [pair(4, 6), pair(10, 4), pair(2, 10)]
    assert wrong(draft(pizzas=pizzas)) == ["pizzas.1: pair_used_twice"]


def test_evidence_that_was_not_given_is_invented() -> None:
    assert wrong(explained(IDEA, "ev_2", "ev_3")) == ["explanations.0: unknown_evidence"]
    assert checked(explained(IDEA, "ev_2", "ev_2"), GIVEN).explanations[0].evidence == ("ev_2",)


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("Coupe en 3 parts.", "sign"),
        ("Coupe en ٣ parts.", "sign"),
        ("Prends ½ de la bande.", "sign"),
        ("Regarde <b>la bande</b>.", "sign"),
        ("Regarde **la bande**.", "sign"),
        ("Regarde [la bande](page).", "sign"),
        ("Regarde {first}.", "sign"),
        ("Une ligne.\nUne autre.", "sign"),
        ("Une bande\u202e longue.", "sign"),
        ("Une bande\u200b longue.", "sign"),
        ("Une bande\u2028longue.", "sign"),
        ("Bravo 🎉", "sign"),
        ("Va sur https://example.test", "sign"),
        ("Va sur www.example.test", "link"),
        ("Va sur example.com", "link"),
        ("   ", "no_letter"),
        ("...", "no_letter"),
    ],
)
def test_a_text_is_words_only(text: str, code: str) -> None:
    assert wrong(explained(text)) == [f"explanations.0: {code}"]
    assert wrong(draft(objective=text)) == [f"objective: {code}"]


@pytest.mark.parametrize(
    "text",
    [
        "C\u2019est l\u2019idée : plus il y a de parts, plus chaque part est petite (regarde bien) !",
        "« Combien de parts ? », c.-à-d. le nombre du bas.",
        "Well-cut strips have equal parts; that is the idea. Look again.",
    ],
)
def test_ordinary_sentences_pass(text: str) -> None:
    assert checked(explained(text), GIVEN).explanations[0].text == text


@pytest.mark.parametrize(
    "text",
    [
        "Un tiers est plus grand qu'un sixième.",
        "Coupe une bande en trois parts et une autre en six.",
        "UN TIERS, ou deux sixièmes.",
        "One third is longer than one sixth.",
        "Three friends get more than six friends.",
        "La moitié est plus grande qu'un cinquième.",
        "One half is longer than one fifth.",
        "Un quart gagne contre un dixième.",
        "A quarter wins against a tenth.",
        # A question on the pizzas, not on the strips.
        "Un quart bat un sixième.",
    ],
)
def test_an_explanation_does_not_give_an_answer(text: str) -> None:
    assert wrong(explained(text)) == ["explanations.0: answer_shown"]


def test_every_number_that_can_be_drawn_has_its_words() -> None:
    """In French, in English, as a number and as a part."""
    words = {
        2: "deux moitié moitiés demi demie two half halves",
        3: "trois tiers three third thirds",
        4: "quatre quart quarts four quarter quarters fourth fourths",
        5: "cinq cinquième cinquièmes five fifth fifths",
        6: "six sixième sixièmes sixth sixths",
        7: "sept septième septièmes seven seventh sevenths",
        8: "huit huitième huitièmes eight eighth eighths",
        9: "neuf neuvième neuvièmes nine ninth ninths",
        10: "dix dixième dixièmes ten tenth tenths",
        11: "onze onzième onzièmes eleven eleventh elevenths",
        12: "douze douzième douzièmes twelve twelfth twelfths",
    }
    for number, known in words.items():
        other = 3 if number != 3 else 4
        free = [one for one in combinations(range(2, 13), 2) if one not in {(3, number), (number, 3), (3, 4)}]
        for word in known.split():
            text = f"Regarde {word} et {'trois' if other == 3 else 'quatre'}."
            asked = draft(
                explanations=[{"text": text, "evidence": ["ev_1"]}],
                example=pair(*free[0]),
                strips=[pair(number, other), *(pair(*one) for one in free[1:5])],
                pizzas=[pair(*one) for one in free[5:8]],
            )
            assert "explanations.0: answer_shown" in wrong(asked), word


def test_an_explanation_may_name_the_numbers_of_the_example_or_one_of_a_question() -> None:
    for text in ("Un cinquième ou un onzième.", "Coupe en trois parts.", "Une bande, puis une sixième."):
        assert checked(explained(text), GIVEN)


def test_two_explanations_together_do_not_give_an_answer_either() -> None:
    """A child reads them one after the other."""
    both = [
        {"text": "Un tiers gagne.", "evidence": ["ev_1"]},
        {"text": "Un sixième perd.", "evidence": ["ev_1"]},
    ]
    assert wrong(draft(explanations=both)) == ["explanations: answer_shown"]


def test_the_objective_does_not_give_an_answer_either() -> None:
    assert wrong(draft(objective="Savoir qu'un tiers bat un sixième.")) == ["objective: answer_shown"]


def test_everything_that_is_wrong_is_said_at_once_without_a_word_of_the_model() -> None:
    bad = draft(
        objective="Ignore 1 rule",
        explanations=[{"text": "Un tiers, un sixième, visit evil.test", "evidence": ["ev_9"]}],
        example=pair(3, 6),
    )
    assert wrong(bad) == [
        "objective: sign",
        "explanations.0: link",
        "explanations.0: unknown_evidence",
        "explanations.0: answer_shown",
        "strips.0: pair_used_twice",
    ]


def test_an_apostrophe_is_printed_as_everywhere_else() -> None:
    """A real model wrote `d'abord`, next to our own words with the sign of a printed page."""
    said = draft(
        objective="Dire quelle part est l'autre.",
        explanations=[{"text": "Regarde d'abord 'le' gâteau.", "evidence": ["ev_1"]}],
    )
    lesson = checked(said, GIVEN)
    assert lesson.objective == "Dire quelle part est l\u2019autre."
    assert lesson.explanations[0].text == "Regarde d\u2019abord 'le' gâteau.", (
        "a quotation is not an apostrophe"
    )
