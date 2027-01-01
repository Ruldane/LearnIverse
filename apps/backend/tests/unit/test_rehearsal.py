"""The cases of the writer, asked for real by a person: what is printed, and what is never asked."""

import asyncio

import pytest
from tests.unit.test_writer import CASES, Script, bad, good

from learniverse.ai.gateway.contracts import Unavailable
from learniverse.ai.writer.repairs import SENTENCES
from learniverse.entrypoints.rehearsal import rehearse


def run(script: Script, *names: str) -> str:
    return "\n".join(asyncio.run(rehearse(script.step(""), names)))


def test_a_lesson_is_printed_with_its_cost() -> None:
    script = Script(good())
    said = run(script, "fractions")
    assert CASES["fractions"]["a_person_looks_for"] in said
    assert "drafted, as the case says" in said
    assert '"objective"' in said
    assert "900 + 300 tokens" in said
    [(_, order)] = script.asked
    assert [one.text for one in order.material] == [one["text"] for one in CASES["fractions"]["passages"]]


def test_what_was_refused_is_printed_and_both_orders_are_counted() -> None:
    said = run(Script(bad(), good()), "fractions")
    assert SENTENCES["sign"] in said
    assert "1800 + 600 tokens" in said


def test_another_end_than_the_one_of_the_case_is_said() -> None:
    assert "needs_evidence, and the case says drafted" in run(Script('{"lesson": null}'), "fractions")


def test_a_call_that_was_not_made_costs_nothing() -> None:
    assert "0 + 0 tokens" in run(Script(Unavailable(reason="busy")), "fractions")


def test_the_cost_is_in_cents_with_the_price_of_the_model() -> None:
    script = Script(bad(), good())
    script.model = "claude-opus-5-6"
    # Two orders, each with 900 tokens at 4 dollars for a million, and 300 at 20.
    assert "1.92 cents" in run(script, "fractions")


@pytest.mark.parametrize("names", [(), ("unknown",), ("fractions", "unknown")])
def test_nothing_is_asked_without_known_names(names: tuple[str, ...]) -> None:
    script = Script(good())
    with pytest.raises(SystemExit, match="instruction_in_evidence"):
        run(script, *names)
    assert script.asked == []
