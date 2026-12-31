"""What identity needs from outside. Every method can raise `Unavailable`."""

from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.identity.domain import Attempt, SignedIn, Workspace


class Provider(Protocol):
    async def sign_in_url(self, attempt: Attempt, language: str) -> str: ...

    async def exchange(self, code: str, attempt: Attempt) -> SignedIn:
        """Raise `Refused` unless the token was made by this provider, for this client and this attempt,
        just after the person typed their password."""
        ...

    async def sign_out_url(self, id_token: str, language: str) -> str: ...


class Sessions(Protocol):
    async def open(self, token_hash: bytes, person: SignedIn, replaces: bytes | None) -> None:
        """Raise `Refused` when the account is disabled."""
        ...

    async def enter(self, token_hash: bytes, new_hash: bytes, workspace_id: UUID, profile_id: UUID) -> bool:
        """Replace the session of an adult by one that belongs to a profile, until the same hour."""
        ...

    async def actor_of(self, token_hash: bytes) -> Actor | None:
        """Count as a use. None when the session is unknown, too old, or its account disabled."""
        ...

    async def close(self, token_hash: bytes) -> str | None:
        """Return the ID token of the session that ended, if there was one."""
        ...


class Workspaces(Protocol):
    async def of(self, actor: Actor) -> list[Workspace]:
        """The spaces that this person can enter now, the oldest membership first."""
        ...

    async def open_family(self, actor: Actor) -> None:
        """Open the one family space that this person can open. Change nothing when it was opened before."""
        ...
