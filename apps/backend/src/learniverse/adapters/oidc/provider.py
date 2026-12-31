"""OpenID Connect, authorization code with PKCE. Tokens are read here and go no further."""

from urllib.parse import urlencode

import httpx2

from learniverse.adapters.oidc.issuer import Issuer
from learniverse.adapters.oidc.settings import OidcSettings
from learniverse.modules.identity.public import Attempt, Refused, SignedIn


class OidcProvider:
    def __init__(self, settings: OidcSettings, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        self._settings = settings
        self._issuer = Issuer(settings, transport)

    async def aclose(self) -> None:
        await self._issuer.aclose()

    async def sign_in_url(self, attempt: Attempt, language: str) -> str:
        endpoint = (await self._issuer.discover())["authorization_endpoint"]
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
        places = await self._issuer.discover()
        form = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self._settings.redirect_uri,
            "code_verifier": attempt.verifier,
        }
        login = (self._settings.client_id, self._settings.client_secret)
        answer = await self._issuer.call("POST", places["token_endpoint"], data=form, auth=login)
        id_token = answer.get("id_token")
        if not isinstance(id_token, str):
            raise Refused("no ID token")
        client = self._settings.client_id
        claims = await self._issuer.read(
            id_token, client, nonce={"essential": True, "value": attempt.nonce}, azp={"value": client}
        )
        return SignedIn(self._settings.issuer, claims["sub"], id_token)

    async def sign_out_url(self, id_token: str, language: str) -> str:
        endpoint = (await self._issuer.discover())["end_session_endpoint"]
        back = f"{self._settings.public_url}/?lang={language}"
        query = {"id_token_hint": id_token, "post_logout_redirect_uri": back, "ui_locales": language}
        return f"{endpoint}?{urlencode(query)}"
