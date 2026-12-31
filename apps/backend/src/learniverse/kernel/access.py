"""Who acts. Built from a verified session only, never from a request."""

from dataclasses import dataclass, field, replace
from typing import Self
from uuid import UUID


@dataclass(frozen=True)
class Actor:
    """An adult, or one child in the session or the assistant that the adult opened for them."""

    user_id: UUID
    workspace_id: UUID | None = None
    profile_id: UUID | None = None
    # An application that an adult connected speaks for the child.
    by_assistant: bool = field(default=False, kw_only=True)

    @property
    def is_learner(self) -> bool:
        return self.profile_id is not None

    def at(self, workspace_id: UUID) -> Self:
        """The same person in a workspace that a request named. PostgreSQL checks the right to be there."""
        return replace(self, workspace_id=workspace_id)
