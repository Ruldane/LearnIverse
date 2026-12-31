"""What identity needs from outside. Every method can raise `Unavailable`."""

from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.identity.domain import AssistantToken, Attempt, SignedIn, Workspace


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


class AssistantTokens(Protocol):
    async def read(self, token: str) -> AssistantToken:
        """Raise `Refused` unless this provider made the token for our MCP server, just after a password."""
        ...


class Assistants(Protocol):
    """The one child that the assistants of an adult can act for. Nobody at first."""

    async def open_to(self, actor: Actor, profile_id: UUID) -> None:
        """Another child ends the access of the tokens made before. The same child changes nothing.

        The caller checked that this adult sees the profile, in the workspace of `actor`.
        """
        ...

    async def close(self, actor: Actor) -> None: ...

    async def profile_of(self, actor: Actor) -> UUID | None: ...

    async def child_for(self, token: AssistantToken) -> Actor | None:
        """None when no child is open. Never the adult.

        Raise `Refused` for a disabled account, or a token older than the choice of the child.
        """
        ...


class Workspaces(Protocol):
    async def of(self, actor: Actor) -> list[Workspace]:
        """The spaces that this person can enter now, the oldest membership first."""
        ...

    async def open_family(self, actor: Actor) -> None:
        """Open the one family space that this person can open. Change nothing when it was opened before."""
        ...
