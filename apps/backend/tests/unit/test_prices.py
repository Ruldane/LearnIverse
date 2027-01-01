"""What a call costs, in millionths of a dollar."""

import pytest
from tests.fakes.provider import order

from learniverse.adapters.providers.fixture import FixtureProvider
from learniverse.ai.gateway.budgets import OVERHEAD
from learniverse.ai.gateway.contracts import Usage
from learniverse.ai.gateway.prices import PRICES, Price, most_cost, real_cost
from learniverse.entrypoints.gateway import TRIED

MILLION = 1_000_000


def used(read: int, written: int) -> Usage:
    return Usage(input_tokens=read, output_tokens=written)


def test_what_is_written_costs_more_than_what_is_read() -> None:
    """4 and 20 dollars for a million tokens, read on the page of Anthropic on 2027-01-01."""
    assert real_cost("claude-opus-5-6", used(MILLION, 0)) == 4 * MILLION
    assert real_cost("claude-opus-5-6", used(0, MILLION)) == 20 * MILLION
    assert real_cost("claude-opus-5-6", used(238, 12)) == 1_192, "the first real call"


def test_an_amount_is_rounded_up() -> None:
    cheap = Price(read=100_000, written=500_000)
    assert cheap.of(1, 0) == 1, "a tenth of a millionth is not nothing"
    assert cheap.of(10, 0) == 1
    assert cheap.of(10, 1) == 2
    assert cheap.of(0, 0) == 0


def test_a_model_without_a_price_has_no_cost_and_is_never_free() -> None:
    assert real_cost("claude-opus-9", used(1, 1)) is None


@pytest.mark.parametrize("model", [*TRIED, FixtureProvider.model])
def test_every_model_that_can_be_started_has_a_price(model: str) -> None:
    assert model in PRICES


def test_only_the_invented_provider_is_free() -> None:
    assert real_cost("fixture/1", used(1_000, 1_000)) == 0
    assert [model for model, price in PRICES.items() if not (price.read and price.written)] == ["fixture/1"]


def test_the_most_is_counted_with_the_dearest_price(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(PRICES, "dear-to-read", Price(read=90 * MILLION, written=0))
    monkeypatch.setitem(PRICES, "dear-to-write", Price(read=0, written=9_000 * MILLION))
    assert most_cost(1_000, 10) == 90_000
    assert most_cost(10, 1_000) == 9_000_000


def test_the_most_is_never_under_what_an_order_costs() -> None:
    asked = order()
    read = len(asked.model_dump_json().encode()) + OVERHEAD
    for model in PRICES:
        real = real_cost(model, used(read, asked.most_output_tokens))
        assert real is not None
        assert most_cost(read, asked.most_output_tokens) >= real
