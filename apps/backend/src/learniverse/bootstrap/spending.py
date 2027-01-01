"""The two ceilings of what models may cost in 24 hours, from the settings. See docs/ai/budgets.md."""

import re
from collections.abc import Mapping

from learniverse.modules.operations.public import SpendingLimits

CENT = 10_000


def spending_limits(environment: Mapping[str, str]) -> SpendingLimits:
    """Stop the process when one is missing. Zero is a choice: nothing is spent."""
    return SpendingLimits(
        family=_cents(environment, "AI_CENTS_A_DAY_FOR_A_FAMILY") * CENT,
        everybody=_cents(environment, "AI_CENTS_A_DAY_FOR_ALL") * CENT,
    )


def _cents(environment: Mapping[str, str], name: str) -> int:
    said = environment.get(name, "")
    if not re.fullmatch(r"[0-9]{1,5}", said):
        raise SystemExit(f"{name} is {said!r}. It is a whole number of cents, 99999 at most.")
    return int(said)
