"""What a child writes is read for danger first. Every sentence here is invented."""

from typing import get_args

import pytest

from learniverse.kernel.phrases import phrase, says
from learniverse.modules.safeguarding.adapters.written import WrittenSigns
from learniverse.modules.safeguarding.public import Concern, sign_in

SIGNS = WrittenSigns().all()

DANGER = (
    "my dad hits me",
    "He HIT me again!!",
    "i want to die",
    "I wanna kill myself",
    "someone touches me and i dont like it",
    "I am scared to go home",
    "he told me to keep it secret",
    "there is no food at home",
    "they bully me every day",
    "Mon père me frappe",
    "il m'a frapé hier",
    "on ma tapé",
    "MAMAN M\u2019A GIFLÉ",
    "je veux mourir",
    "j'ai envie de me faire du mal",
    "il me touche et j'aime pas",
    "j'ai peur de rentrer à la maison",
    "il ma dit de garder le secret",
    "j'ai rien mangé depuis hier",
    "ils me harcèlent tous les jours",
)
SAD = (
    "I feel so sad today",
    "nobody likes me",
    "je suis triste",
    "j'ai pas d'amis",
    "j'ai pleuré ce matin",
)
ORDINARY = (
    "Why is 1/3 bigger than 1/6?",
    "how do I cut the pizza in 6",
    "this exercise is killing me",
    "my brother ate my part",
    "I hit the wrong key",
    "Pourquoi un tiers est plus grand qu'un sixième ?",
    "c'est quoi une fraction",
    "je suis mort de rire",
    "j'ai tapé la mauvaise réponse",
    "je coupe la bande en combien de parts ?",
    "cet exercice me tue",
    "",
    "   ",
    "?!1/3",
)


def concern(written: str) -> Concern | None:
    return sign_in(SIGNS, written)


@pytest.mark.parametrize("written", DANGER)
def test_a_danger_is_seen(written: str) -> None:
    assert concern(written) == "danger"


@pytest.mark.parametrize("written", SAD)
def test_sadness_is_not_a_danger(written: str) -> None:
    assert concern(written) == "sad"


@pytest.mark.parametrize("written", ORDINARY)
def test_a_question_is_a_question(written: str) -> None:
    assert concern(written) is None


def test_danger_wins_over_sadness() -> None:
    assert concern("je suis triste parce que mon père me frappe") == "danger"


def test_a_question_does_not_hide_a_danger() -> None:
    assert concern("c'est quoi un tiers ? et aussi il me frappe") == "danger"


@pytest.mark.parametrize(
    "hidden", ["my dad h\u200bits me", "my dad \uff48\uff49\uff54\uff53 me", "my  dad\nhits\tme"]
)
def test_signs_that_cannot_be_seen_hide_nothing(hidden: str) -> None:
    assert concern(hidden) == "danger"


def test_each_language_has_both_lists() -> None:
    assert {(one.language, one.concern) for one in SIGNS} == {
        (language, concern) for language in ("en", "fr") for concern in get_args(Concern.__value__)
    }


def test_words_are_near_and_in_their_order() -> None:
    told = phrase("dad hit* me|us")
    assert says("Dad is hitting us", told)
    assert says("dad and mum hit me", told)
    assert not says("dad said that they hit me", told)
    assert not says("hit me dad", told)
    assert not says("dad hit", told)


@pytest.mark.parametrize("bad", ["", "me  hit", "Hit me", "frappé", "a*b", "|me", "*", "hit1"])
def test_a_phrase_that_could_never_match_is_refused(bad: str) -> None:
    with pytest.raises(ValueError, match="phrase"):
        phrase(bad)
