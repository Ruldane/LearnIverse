"""What a call costs, in millionths of a dollar. Always a whole number, rounded up. See ADR 0042."""

from dataclasses import dataclass

from learniverse.ai.gateway.contracts import Usage

MILLION = 1_000_000


@dataclass(frozen=True)
class Price:
    """For a million tokens. What a model thinks is written too, even when nobody reads it."""

    read: int
    written: int

    def of(self, read: int, written: int) -> int:
        return -(-(read * self.read + written * self.written) // MILLION)


# Read on 2027-01-01: https://platform.claude.com/docs/en/about-claude/pricing
# No order asks for what costs more there: a cache, the fast mode, or a region.
PRICES = {
    "fixture/1": Price(read=0, written=0),
    "claude-opus-5-6": Price(read=4 * MILLION, written=20 * MILLION),
}


def most_cost(read: int, written: int) -> int:
    """With the dearest model: who asks does not know which one will answer."""
    return max(price.of(read, written) for price in PRICES.values())


def real_cost(model: str, usage: Usage) -> int | None:
    """None when this model has no price here. It is then counted at the most, never for nothing."""
    price = PRICES.get(model)
    return price.of(usage.input_tokens, usage.output_tokens) if price else None
