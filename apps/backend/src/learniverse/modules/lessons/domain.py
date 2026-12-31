"""Written activities, by name. A name says nothing about the child who receives it."""

from typing import Literal

# Not a `type` statement: it would become a reference in the public contract, that some clients cannot follow.
Language = Literal["en", "fr"]
type ActivityName = Literal["biscuits", "chocolate", "flour"]
