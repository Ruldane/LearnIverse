"""The sign-in service as this process reaches it, and the checks that every token goes through."""

from typing import Any

import httpx2
from joserfc import jwt
from joserfc.errors import JoseError
from joserfc.jwk import KeySet

from learniverse.adapters.oidc.settings import IssuerSettings
from learniverse.kernel.errors import Unavailable
from learniverse.modules.identity.public import Refused

TIMEOUT_S = 3
# Only a public key of the provider can verify this one. `none` and shared-secret algorithms are refused.
ALGORITHMS = ["RS256"]
CLOCK_DIFFERENCE_S = 5
# Between the password and the token. More means that the service answered from its memory.
PASSWORD_AGE_S = 30


class Issuer:
    """Nothing is cached: a new key or a stopped provider is seen at once, for two small local calls."""

    def __init__(self, settings: IssuerSettings, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        self._settings = settings
        self._http = httpx2.AsyncClient(transport=transport, timeout=TIMEOUT_S, trust_env=False)

    async def aclose(self) -> None:
        await self._http.aclose()

    async def discover(self) -> dict[str, Any]:
        places = await self.call("GET", f"{self._settings.internal_url}/.well-known/openid-configuration")
        if places.get("issuer") != self._settings.issuer:
            raise Unavailable("sign-in service: another issuer, check PUBLIC_URL")
        return places

    async def read(self, token: str, audience: str, **expected: Any) -> dict[str, Any]:
        """The claims of a token made by this service, for this audience, just after a password."""
        keys = await self.call("GET", (await self.discover())["jwks_uri"])
        try:
            claims = jwt.decode(token, KeySet.import_key_set(keys), algorithms=ALGORITHMS).claims  # type: ignore[arg-type]
            jwt.JWTClaimsRegistry(
                leeway=CLOCK_DIFFERENCE_S,
                iss={"essential": True, "value": self._settings.issuer},
                exp={"essential": True},
                iat={"essential": True},
                **expected,
            ).validate(claims)
        except (JoseError, ValueError) as error:
            raise Refused(f"token: {type(error).__name__}") from None
        # Only for us: a token shared with another client could be replayed by it.
        if claims.get("aud") not in (audience, [audience]):
            raise Refused("token: another audience")
        if not isinstance(claims.get("sub"), str) or not claims["sub"]:
            raise Refused("token: no subject")
        # A person can change the address of the sign-in page. Nobody can change this signed time.
        typed = claims.get("auth_time")
        if not isinstance(typed, int) or claims["iat"] - typed > PASSWORD_AGE_S:
            raise Refused("token: the password was not just typed")
        return claims

    async def call(self, method: str, url: str, **options: Any) -> dict[str, Any]:
        try:
            response = await self._http.request(method, url, **options)
            if response.status_code in (400, 401) and method == "POST":
                raise Refused("the sign-in service refused the code")
            response.raise_for_status()
            answer = response.json()
        except (httpx2.HTTPError, ValueError) as error:
            raise Unavailable(f"sign-in service: {type(error).__name__}") from None
        if not isinstance(answer, dict):
            raise Unavailable("sign-in service: unexpected answer")
        return answer
