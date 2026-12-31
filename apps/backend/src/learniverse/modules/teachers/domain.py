"""Written teachers. They are things of a pencil case, so that nobody takes them for a person."""

from dataclasses import dataclass
from typing import Literal

type TeacherId = Literal["bo", "lina", "pico"]
NAMES: dict[TeacherId, str] = {"bo": "Bo", "lina": "Lina", "pico": "Pico"}


@dataclass(frozen=True)
class Teacher:
    id: TeacherId
    name: str
    about: str
    # True for every problem: a teacher does not know which one the child received.
    opening: str
    # True for every pair of strips, and it never says which piece is longer.
    looking: str
