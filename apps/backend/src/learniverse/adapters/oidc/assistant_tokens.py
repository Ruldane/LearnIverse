"""The token that an MCP client brings. It came from the sign-in service, not from us."""

from datetime import UTC, datetime

import httpx2

from learniverse.adapters.oidc.issuer import Issuer
from learniverse.adapters.oidc.settings import IssuerSettings
from learniverse.modules.identity.public import AssistantToken, Refused

# The one client of this kind, see infra/identity/assistant.json. It is public: its name proves nothing alone.
CLIENT_ID = "learniverse-assistant"


class OidcAssistantTokens:
    def __init__(
        self, settings: IssuerSettings, audience: str, transport: httpx2.AsyncBaseTransport | None = None
    ) -> None:
        self._settings, self._audience = settings, audience
        self._issuer = Issuer(settings, transport)

    async def aclose(self) -> None:
        await self._issuer.aclose()

    async def read(self, token: str) -> AssistantToken:
        # `typ` tells an access token from an ID token signed with the same key.
        claims = await self._issuer.read(
            token,
            self._audience,
            azp={"essential": True, "value": CLIENT_ID},
            typ={"essential": True, "value": "Bearer"},
        )
        scope = claims.get("scope", "")
        if not isinstance(scope, str):
            raise Refused("token: unreadable scope")
        issued_at = datetime.fromtimestamp(claims["iat"], UTC)
        return AssistantToken(self._settings.issuer, claims["sub"], issued_at, frozenset(scope.split()))
