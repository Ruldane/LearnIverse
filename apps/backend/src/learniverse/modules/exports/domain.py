"""What can be made into a file, on which paper, and for whom."""

from typing import Literal

Page = Literal["worksheet", "answers"]
Paper = Literal["a4", "letter"]

FOR_ADULTS_ONLY: frozenset[Page] = frozenset({"answers"})
