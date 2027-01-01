"""A child who says that something is wrong, and what the owner of the application is told about it."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

# The child touches a sentence. No word of a child is kept.
type Reason = Literal["hurt", "very_bad", "something_else"]


@dataclass(frozen=True)
class Alert:
    """Everything that may leave in an e-mail: not who, and not why."""

    id: UUID
    raised_at: datetime
    tries: int


@dataclass(frozen=True)
class RaisedAlert:
    """What the owner reads on the page, and nobody else."""

    id: UUID
    raised_at: datetime
    reason: Reason
    # Empty once the child, or the account of the adult, was erased.
    alias: str | None
    account: str | None
    sent_at: datetime | None
    read_at: datetime | None
