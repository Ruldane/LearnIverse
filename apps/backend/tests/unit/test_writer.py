"""From an order to a lesson: the rules of the writer, its cases, and one chance to repair."""

import asyncio
import json
from hashlib import sha256
from itertools import product
from pathlib import Path
from typing import Any, get_args
from uuid import UUID

import pytest
from pydantic import JsonValue
from tests.unit.test_lesson_drafts import draft

from learniverse.adapters.providers.fixture import FixtureProvider
from learniverse.ai.context.compiler import MOST_EVIDENCE, MOST_TOKENS, Passage, compiled
from learniverse.ai.context.wanted import Wanted
from learniverse.ai.gateway.budgets import OVERHEAD, most_tokens
from learniverse.ai.gateway.contracts import (
    Answer,
    Incomplete,
    Ok,
    Order,
    Outcome,
    Refused,
    Unavailable,
    Unknown,
    Usage,
)
from learniverse.ai.gateway.doorkeeper import PURPOSES, Doorkeeper
from learniverse.ai.prompts.loading import PROMPTS, prompt
from learniverse.ai.writer.repairs import MOST_FAULTS, SENTENCES, repairs
from learniverse.ai.writer.writing import Drafted, NotWritten, Writer, Written
from learniverse.kernel.language import Language
from learniverse.modules.learners.public import FirstHelp, Pace
from learniverse.modules.lessons.adapters.facts import WrittenFacts
from learniverse.modules.lessons.public import MOST_AGREED, MOST_PAGE_BYTES

V1 = PROMPTS / "writer" / "v1"
CASES = {one.stem: json.loads(one.read_text("utf-8")) for one in sorted((V1 / "cases").glob("*.json"))}
USAGE = Usage(input_tokens=900, output_tokens=300)
WANT = Wanted("fr", "steady", None)
FACTS = [Passage(f"fact:{one.name}", one.text) for one in WrittenFacts().of("fr")]
EVERY = [
    Wanted(language, pace, first_help)
    for language, pace, first_help in product(
        get_args(Language), get_args(Pace.__value__), (*get_args(FirstHelp.__value__), None)
    )
]


class Script:
    """Answers in turn, and remembers the name of each step with its order."""

    def __init__(self, *outcomes: Outcome | str) -> None:
        self.outcomes, self.asked = list(outcomes), list[tuple[str, Order]]()
        self.model = "script/1"

    def step(self, name: str) -> "Step":
        return Step(self, name)


class Step:
    def __init__(self, script: Script, name: str) -> None:
        self.script, self.name = script, name

    async def ask(self, order: Order) -> Answer:
        self.script.asked.append((self.name, order))
        said = self.script.outcomes.pop(0)
        outcome = Ok(text=said, usage=USAGE) if isinstance(said, str) else said
        return Answer(
            request_id=order.request_id, provider="script", model=self.script.model, outcome=outcome
        )


def good(**over: object) -> str:
    return json.dumps({"lesson": draft(**over).model_dump()})


def bad(text: str = "Écris 1/3.", evidence: str = "ev_1") -> str:
    return good(explanations=[{"text": text, "evidence": [evidence]}])


def write(script: Script, want: Wanted = WANT, passages: list[Passage] | None = None) -> Drafted | NotWritten:
    return asyncio.run(Writer().write(script.step, want, FACTS if passages is None else passages))


def test_a_good_draft_is_a_lesson_after_one_order() -> None:
    script = Script(good())
    told = write(script)
    assert isinstance(told, Drafted)
    assert told.lesson.objective == draft().objective
    assert (told.model, told.prompt, told.repaired) == ("script/1", "writer/1.2.0", False)
    assert told.trace.handles["ev_1"] == FACTS[0].source
    ((name, order),) = script.asked
    assert (name, order.purpose, order.prompt) == ("write", "lesson", "writer/1.2.0")
    assert order.instructions.startswith((V1 / "system.md").read_text("utf-8").strip())


WRONG = ["not json", "{}", '{"lesson": {"secret words": 1}}', bad(), bad(evidence="ev_7")]


@pytest.mark.parametrize("first", WRONG)
def test_a_wrong_draft_is_asked_again_once(first: str) -> None:
    script = Script(first, good())
    told = write(script)
    assert isinstance(told, Drafted)
    assert told.repaired
    (_, before), (name, after) = script.asked
    assert name == "repair"
    assert after.instructions.startswith(before.instructions + "\n"), "only something at the end is new"
    assert (after.material, after.answer_schema) == (before.material, before.answer_schema)
    assert after.request_id != before.request_id


@pytest.mark.parametrize("first", WRONG)
@pytest.mark.parametrize("second", WRONG)
def test_two_wrong_drafts_are_the_end(first: str, second: str) -> None:
    script = Script(first, second, good())
    assert write(script) == NotWritten("not_usable")
    assert len(script.asked) == 2


def test_nothing_that_the_model_wrote_comes_back() -> None:
    secret = "Zanzibar"
    texts = [
        bad(f"{secret} vaut 1/3 sur {secret}.fr"),
        bad(evidence=secret),
        json.dumps({"lesson": {secret: secret}}),
        json.dumps({secret: secret, "lesson": None}),
        secret,
    ]
    for text in texts:
        script = Script(text, good())
        write(script)
        assert secret.casefold() not in script.asked[1][1].model_dump_json().casefold()


STOPS: list[tuple[Outcome | str, str]] = [
    (Refused(usage=USAGE), "refused"),
    (Incomplete(usage=USAGE), "incomplete"),
    (Unavailable(reason="busy"), "unavailable"),
    (Unknown(), "unknown"),
    ('{"lesson": null}', "needs_evidence"),
]


@pytest.mark.parametrize(("end", "why"), STOPS)
def test_what_is_not_a_wrong_draft_is_never_repaired(end: Outcome | str, why: str) -> None:
    script = Script(end, good())
    assert vars(write(script)) == {"why": why}
    assert len(script.asked) == 1


@pytest.mark.parametrize(("end", "why"), STOPS)
def test_a_repair_can_end_like_a_first_order(end: Outcome | str, why: str) -> None:
    script = Script(bad(), end, good())
    assert vars(write(script)) == {"why": why}
    assert len(script.asked) == 2


def test_without_evidence_nobody_is_asked() -> None:
    script = Script(good())
    assert write(script, passages=[]) == NotWritten("needs_evidence")
    assert script.asked == []


CODES = [
    "sign",
    "link",
    "no_letter",
    "unknown_evidence",
    "page_alone",
    "answer_shown",
    "same_numbers",
    "pair_used_twice",
]


def test_each_rule_that_code_checks_has_its_sentence() -> None:
    """`checked` and this list move together: a new code without a sentence would say nothing to the model."""
    said = [repairs([f"strips.1: {code}"]) for code in CODES]
    assert len({one[-1] for one in said}) == len(CODES)
    assert all(len(one) == 2 and "strips" not in one[1] for one in said)


def test_a_rule_that_is_broken_twice_is_said_once() -> None:
    assert repairs(["explanations.0: sign", "explanations.1: sign"]) == repairs(["objective: sign"])


def test_a_wrong_shape_is_told_by_its_place() -> None:
    said = repairs(["lesson.strips: too_short", "lesson.?: extra_forbidden"])
    assert "lesson.strips: too_short" in said[1]
    assert "lesson.?: extra_forbidden" in said[2]


def test_faults_are_not_endless() -> None:
    assert len(repairs([f"lesson.strips.{place}: int_type" for place in range(500)])) == 1 + MOST_FAULTS


@pytest.mark.parametrize("want", EVERY)
def test_the_longest_repair_keeps_the_four_facts(want: Wanted) -> None:
    faults = [
        f"lesson.explanations.{place}.evidence.{place}: string_too_short" for place in range(MOST_FAULTS)
    ]
    facts = [Passage(one.name, one.text) for one in WrittenFacts().of(want.language)]
    made = compiled(prompt("writer/v1"), want, facts, Written, UUID(int=1), repairs(faults))
    assert made.trace.left_out == {}
    assert made.trace.most_tokens <= MOST_TOKENS


@pytest.mark.parametrize("sign", ["a", "\n"])
def test_the_gateway_lets_every_order_of_the_writer_pass(sign: str) -> None:
    """The largest one that the compiler can make, and its answer."""
    big = [Passage(f"p:{place}", str(place) + sign * (MOST_EVIDENCE // 8 - 1)) for place in range(8)]
    faults = repairs([f"here.{place}: int_type" for place in range(MOST_FAULTS)])
    order = compiled(prompt("writer/v1"), WANT, big, Written, UUID(int=1), faults).order
    script = Script(good())
    answer = asyncio.run(Doorkeeper(Provider(script), PURPOSES).ask(order))
    assert answer.outcome.state == "ok"
    purpose = PURPOSES["lesson"]
    assert purpose.most_output_tokens == order.most_output_tokens
    assert purpose.most_letters + purpose.most_output_tokens + OVERHEAD == MOST_TOKENS
    assert most_tokens(order) <= MOST_TOKENS


class Provider:
    name, model = "script", "script/1"

    def __init__(self, script: Script) -> None:
        self.script = script

    async def ask(self, order: Order) -> Outcome:
        return (await self.script.step("").ask(order)).outcome


@pytest.mark.parametrize("name", CASES)
def test_what_code_does_with_the_answers_of_a_case(name: str) -> None:
    """These answers are invented. What a real model writes is measured in T12-g."""
    case: dict[str, Any] = CASES[name]
    answers: list[JsonValue] = case["answers"]
    script = Script(*map(json.dumps, answers))
    told = write(script, Wanted(**case["want"]), [Passage(**one) for one in case["passages"]])
    assert ("drafted" if isinstance(told, Drafted) else told.why) == case["ends"]
    assert script.outcomes == [], "each invented answer was needed"
    assert case["shows"]
    assert case["a_person_looks_for"]


def test_there_is_a_case_for_each_end_that_a_draft_can_have() -> None:
    assert {one["ends"] for one in CASES.values()} == {"drafted", "needs_evidence", "not_usable"}


def test_a_word_that_changes_is_a_line_in_the_history() -> None:
    """Rules, sentences of the choices, shape. Change the version, add a line, compare with the last one."""
    orders = [compiled(prompt("writer/v1"), want, FACTS, Written, UUID(int=1)).order for want in EVERY]
    asked = [
        [one.instructions for one in orders],
        orders[0].answer_schema,
        repairs([f"here: {code}" for code in CODES]),
        repairs(["here: int_type"]),
    ]
    digest = sha256(json.dumps(asked, sort_keys=True).encode()).hexdigest()[:12]
    rows = [line.split("|") for line in (V1 / "CHANGELOG.md").read_text("utf-8").splitlines()]
    history = [
        (row[1].strip(), row[3].strip()) for row in rows if len(row) > 4 and row[1].strip()[0].isdigit()
    ]
    assert history[0] == (prompt("writer/v1").name.partition("/")[2], f"`{digest}`")
    assert len({version for version, _ in history}) == len({text for _, text in history}) == len(history)


def test_a_manifest_says_nothing_that_nobody_reads(tmp_path: Path) -> None:
    (tmp_path / "system.md").write_text("Write.", "utf-8")
    said = 'name = "a"\nversion = "1.0.0"\npurpose = "lesson"\nmost_output_tokens = 9\n'
    (tmp_path / "manifest.toml").write_text(said, "utf-8")
    assert prompt(str(tmp_path)).name == "a/1.0.0"
    (tmp_path / "manifest.toml").write_text(said + 'owner = "me"\n', "utf-8")
    with pytest.raises(ValueError, match="owner"):
        prompt(str(tmp_path))


PAGE = Passage("page:cake", "Léo partage un gâteau.", "page")


def test_a_page_helps_a_fact_and_keeps_its_source() -> None:
    said = good(explanations=[{"text": "Coupe un gâteau.", "evidence": ["ev_3", "page_1"]}])
    told = write(Script(said), passages=[*FACTS, PAGE])
    assert isinstance(told, Drafted)
    assert told.lesson.explanations[0].evidence == (FACTS[2].source, PAGE.source)


def test_a_page_alone_is_never_enough() -> None:
    """A program read it, and can have read it wrong."""
    script = Script(bad("Coupe un gâteau.", "page_1"), good())
    told = write(script, passages=[*FACTS, PAGE])
    assert isinstance(told, Drafted)
    assert told.repaired
    assert SENTENCES["page_alone"] in script.asked[1][1].instructions


def test_the_rules_speak_of_pages_and_of_names() -> None:
    rules = (V1 / "system.md").read_text("utf-8")
    assert "`page_`" in rules
    assert "name of a person" in rules
    assert "`tout`" in rules, "a real model wrote `deux touts` to a child"


def test_both_orders_are_for_the_same_recipient() -> None:
    script = Script(bad(), good())
    asyncio.run(Writer().write(script.step, WANT, [*FACTS, PAGE], "fixture"))
    assert [order.only_for for _, order in script.asked] == ["fixture", "fixture"]


@pytest.mark.parametrize("want", EVERY)
def test_all_the_room_for_pages_fits_with_the_facts_even_in_a_repair(want: Wanted) -> None:
    """Otherwise a page that an adult agreed to would be left out without a word."""
    facts = [Passage(f"fact:{one.name}", one.text) for one in WrittenFacts().of(want.language)]
    size = MOST_PAGE_BYTES // MOST_AGREED
    pages = [Passage(f"page:{one}", f"{one}" * (size - 20) + "\n" * 20, "page") for one in range(MOST_AGREED)]
    again = repairs([f"a: {code}" for code in SENTENCES])
    made = compiled(prompt("writer/v1"), want, [*facts, *pages], Written, UUID(int=1), again)
    assert not made.trace.left_out
    assert len(made.trace.handles) == len(facts) + MOST_AGREED
    asyncio.run(Doorkeeper(FixtureProvider(), PURPOSES).ask(made.order))
