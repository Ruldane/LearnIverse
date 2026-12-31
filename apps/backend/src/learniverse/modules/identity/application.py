"""Sign in, recognise, sign out. The browser only ever holds random values."""

import hashlib
import secrets
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.identity.domain import Attempt, Refused
from learniverse.modules.identity.ports import Assistants, AssistantTokens, Provider, Sessions


class SignIn:
    def __init__(self, provider: Provider, sessions: Sessions) -> None:
        self._provider = provider
        self._sessions = sessions

    async def start(self, language: str) -> tuple[str, str]:
        """Return where to send the browser, and the secret that it must bring back."""
        attempt = Attempt.new()
        return await self._provider.sign_in_url(attempt, language), attempt.secret

    async def finish(self, secret: str, state: str, code: str, previous: str) -> str:
        """Return the value of a new session. The previous one of this browser ends."""
        attempt = Attempt(secret)
        if not secret or not code or not attempt.started(state):
            raise Refused("the answer does not belong to an attempt of this browser")
        person = await self._provider.exchange(code, attempt)
        token = secrets.token_urlsafe(32)
        await self._sessions.open(_hash(token), person, _hash(previous) if previous else None)
        return token

    async def actor_of(self, token: str) -> Actor | None:
        return await self._sessions.actor_of(_hash(token)) if token else None

    async def enter(self, token: str, workspace_id: UUID, profile_id: UUID) -> str | None:
        """Give the browser to a child. Return the value of the new session, or None if no adult was there.

        The caller checked that this adult sees the profile. Only a new sign-in leads back to the adult.
        """
        new = secrets.token_urlsafe(32)
        entered = await self._sessions.enter(_hash(token), _hash(new), workspace_id, profile_id)
        return new if entered else None

    async def sign_out(self, token: str, language: str) -> str | None:
        """End the session here first, then return where to end it at the provider."""
        id_token = await self._sessions.close(_hash(token)) if token else None
        return await self._provider.sign_out_url(id_token, language) if id_token else None


class AssistantAccess:
    """Recognise an MCP client. A token is worth one child, never the adult who typed the password."""

    def __init__(self, tokens: AssistantTokens, assistants: Assistants) -> None:
        self._tokens, self._assistants = tokens, assistants

    async def recognise(self, token: str) -> tuple[Actor | None, frozenset[str]]:
        """Return the child, if one is open, and the rights of the token. Raise `Refused`."""
        read = await self._tokens.read(token)
        return await self._assistants.child_for(read), read.scopes


def _hash(token: str) -> bytes:
    # The value is random and long, so a slow password hash would add nothing.
    return hashlib.sha256(token.encode()).digest()
