"""The languages in which everything that a learner reads exists."""

from typing import Literal

# Not a `type` statement: it would become a reference in the public contract, that some clients cannot follow.
Language = Literal["en", "fr"]
