"""The two ceilings come from the settings, in cents. A mistake stops the process, never the ceiling."""

import pytest

from learniverse.bootstrap.spending import spending_limits
from learniverse.modules.operations.public import SpendingLimits

GOOD = {"AI_CENTS_A_DAY_FOR_A_FAMILY": "30", "AI_CENTS_A_DAY_FOR_ALL": "100"}


def test_a_cent_is_ten_thousand_millionths_of_a_dollar() -> None:
    assert spending_limits(GOOD) == SpendingLimits(family=300_000, everybody=1_000_000)
    assert spending_limits(dict.fromkeys(GOOD, "0")) == SpendingLimits(family=0, everybody=0)


@pytest.mark.parametrize("name", GOOD)
@pytest.mark.parametrize("value", [None, "", "1.5", "-1", "30 ", "$3", "1e3", "٣", "100000"])
def test_what_is_not_a_number_of_cents_stops_the_process(name: str, value: str | None) -> None:
    """The largest is 999 dollars and 99 cents: more looks like a mistake."""
    said = {**GOOD, name: value} if value is not None else {one: GOOD[one] for one in GOOD if one != name}
    with pytest.raises(SystemExit, match=name):
        spending_limits(said)
