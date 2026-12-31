"""One attempt to sign in, and the person it ends with."""

import base64
import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime
from typing import Self
from uuid import UUID


class Refused(Exception):
    """This answer opens no session. The message is for the log and holds no value that was received."""


@dataclass(frozen=True)
class SignedIn:
    issuer: str
    subject: str
    id_token: str


@dataclass(frozen=True)
class AssistantToken:
    """What an MCP client brings: who typed the password, when, and the rights that were asked for."""

    issuer: str
    subject: str
    issued_at: datetime
    scopes: frozenset[str]


@dataclass(frozen=True)
class Workspace:
    """One space, as one of its members sees it."""

    id: UUID
    kind: str
    role: str


@dataclass(frozen=True)
class Attempt:
    """All derived from one secret that stays in the browser that started. The server stores nothing."""

    secret: str

    @classmethod
    def new(cls) -> Self:
        return cls(secrets.token_urlsafe(32))

    @property
    def state(self) -> str:
        return self._derive("state")

    @property
    def nonce(self) -> str:
        return self._derive("nonce")

    @property
    def verifier(self) -> str:
        return self._derive("verifier")

    @property
    def challenge(self) -> str:
        """PKCE, method S256."""
        return _text(hashlib.sha256(self.verifier.encode()).digest())

    def started(self, state: str) -> bool:
        return hmac.compare_digest(self.state.encode(), state.encode())

    def _derive(self, purpose: str) -> str:
        return _text(hmac.digest(self.secret.encode(), purpose.encode(), "sha256"))


def _text(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode()
