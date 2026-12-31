"""OpenID Connect, authorization code with PKCE. Tokens are read here and go no further."""

from typing import Any
from urllib.parse import urlencode

import httpx2
from joserfc import jwt
from joserfc.errors import JoseError
from joserfc.jwk import KeySet

from learniverse.adapters.oidc.settings import OidcSettings
from learniverse.kernel.errors import Unavailable
from learniverse.modules.identity.public import Attempt, Refused, SignedIn

TIMEOUT_S = 3
# Only a public key of the provider can verify this one. `none` and shared-secret algorithms are refused.
ALGORITHMS = ["RS256"]
CLOCK_DIFFERENCE_S = 5
# Between the password and the token. More means that the service answered from its memory.
PASSWORD_AGE_S = 30


class OidcProvider:
    """Nothing is cached: a new key or a stopped provider is seen at once, for two small local calls."""

    def __init__(self, settings: OidcSettings, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        self._settings = settings
        self._http = httpx2.AsyncClient(transport=transport, timeout=TIMEOUT_S, trust_env=False)

    async def aclose(self) -> None:
        await self._http.aclose()

    async def sign_in_url(self, attempt: Attempt, language: str) -> str:
        endpoint = (await self._discover())["authorization_endpoint"]
        query = {
            "response_type": "code",
            "client_id": self._settings.client_id,
            "redirect_uri": self._settings.redirect_uri,
            # Nothing but an opaque identifier. `profile` or `email` would bring personal data.
            "scope": "openid",
            "state": attempt.state,
            "nonce": attempt.nonce,
            "code_challenge": attempt.challenge,
            "code_challenge_method": "S256",
            "ui_locales": language,
            # Always ask for the password: this is also how an adult takes the browser back from a child.
            "prompt": "login",
        }
        return f"{endpoint}?{urlencode(query)}"

    async def exchange(self, code: str, attempt: Attempt) -> SignedIn:
        places = await self._discover()
        form = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self._settings.redirect_uri,
            "code_verifier": attempt.verifier,
        }
        login = (self._settings.client_id, self._settings.client_secret)
        answer = await self._call("POST", places["token_endpoint"], data=form, auth=login)
        keys = await self._call("GET", places["jwks_uri"])
        id_token = answer.get("id_token")
        if not isinstance(id_token, str):
            raise Refused("no ID token")
        try:
            claims = jwt.decode(id_token, KeySet.import_key_set(keys), algorithms=ALGORITHMS).claims  # type: ignore[arg-type]
            self._validate(claims, attempt.nonce)
        except (JoseError, ValueError) as error:
            raise Refused(f"ID token: {type(error).__name__}") from None
        return SignedIn(self._settings.issuer, claims["sub"], id_token)

    async def sign_out_url(self, id_token: str, language: str) -> str:
        endpoint = (await self._discover())["end_session_endpoint"]
        back = f"{self._settings.public_url}/?lang={language}"
        query = {"id_token_hint": id_token, "post_logout_redirect_uri": back, "ui_locales": language}
        return f"{endpoint}?{urlencode(query)}"

    def _validate(self, claims: dict[str, Any], nonce: str) -> None:
        client = self._settings.client_id
        jwt.JWTClaimsRegistry(
            leeway=CLOCK_DIFFERENCE_S,
            iss={"essential": True, "value": self._settings.issuer},
            exp={"essential": True},
            iat={"essential": True},
            nonce={"essential": True, "value": nonce},
            azp={"value": client},
        ).validate(claims)
        # Only for us: a token shared with another client could be replayed by it.
        if claims.get("aud") not in (client, [client]):
            raise Refused("ID token: another audience")
        if not isinstance(claims.get("sub"), str) or not claims["sub"]:
            raise Refused("ID token: no subject")
        # The person can remove `prompt` from the address. Nobody can change this signed time.
        typed = claims.get("auth_time")
        if not isinstance(typed, int) or claims["iat"] - typed > PASSWORD_AGE_S:
            raise Refused("ID token: the password was not just typed")

    async def _discover(self) -> dict[str, Any]:
        places = await self._call("GET", f"{self._settings.internal_url}/.well-known/openid-configuration")
        if places.get("issuer") != self._settings.issuer:
            raise Unavailable("sign-in service: another issuer, check PUBLIC_URL")
        return places

    async def _call(self, method: str, url: str, **options: Any) -> dict[str, Any]:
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
