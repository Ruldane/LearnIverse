"""What identity needs from outside. Every method can raise `Unavailable`."""

from typing import Protocol
from uuid import UUID

from learniverse.modules.identity.domain import Attempt, SignedIn, Workspace


class Provider(Protocol):
    async def sign_in_url(self, attempt: Attempt, language: str) -> str: ...

    async def exchange(self, code: str, attempt: Attempt) -> SignedIn:
        """Raise `Refused` unless the token was made by this provider, for this client and this attempt."""
        ...

    async def sign_out_url(self, id_token: str, language: str) -> str: ...


class Sessions(Protocol):
    async def open(self, token_hash: bytes, person: SignedIn, replaces: bytes | None) -> None:
        """Raise `Refused` when the account is disabled."""
        ...

    async def user_of(self, token_hash: bytes) -> UUID | None:
        """Count as a use. None when the session is unknown, too old, or its account disabled."""
        ...

    async def close(self, token_hash: bytes) -> str | None:
        """Return the ID token of the session that ended, if there was one."""
        ...


class Workspaces(Protocol):
    async def of(self, user_id: UUID) -> list[Workspace]:
        """The spaces that this person can enter now, the oldest membership first."""
        ...

    async def open_family(self, user_id: UUID) -> None:
        """Open the one family space that this person can open. Change nothing when it was opened before."""
        ...
