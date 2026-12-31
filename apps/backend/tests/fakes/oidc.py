"""A sign-in service in memory. It signs with a real key, and each test can make it lie."""

import base64
import hashlib
import time
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx2
from joserfc import jwt
from joserfc.jwk import KeySet, RSAKey

PUBLIC = "http://127.0.0.1:8080"
ISSUER = f"{PUBLIC}/identity/realms/learniverse"
INTERNAL = "http://identity:8080/identity/realms/learniverse"
CLIENT_ID = "learniverse-web"
CLIENT_SECRET = "synthetic-client"
ASSISTANT = "learniverse-assistant"


class FakeProvider:
    def __init__(self) -> None:
        self.key = RSAKey.generate_key(2048, {"kid": "one"})
        self.signing_key = self.key
        self.claims: dict[str, Any] = {}
        self.issuer = ISSUER
        self.down = False
        # The person typed their password long ago, and the service answers without asking again.
        self.remembers = False
        self.codes: dict[str, dict[str, str]] = {}

    @property
    def transport(self) -> httpx2.MockTransport:
        return httpx2.MockTransport(self._answer)

    def approve(self, authorization_url: str, subject: str = "subject-1") -> dict[str, str]:
        """Play the person who types the right password. Return what the browser brings back."""
        asked = {name: values[0] for name, values in parse_qs(urlsplit(authorization_url).query).items()}
        code = f"code-{len(self.codes)}"
        self.codes[code] = {**asked, "subject": subject}
        return {"code": code, "state": asked["state"]}

    def assistant_token(self, subject: str = "subject-1", **changed: Any) -> str:
        """What the sign-in service gives to an MCP client, a second after the adult opened a profile."""
        now = int(time.time()) + 1
        claims: dict[str, Any] = {"iss": ISSUER, "aud": f"{PUBLIC}/mcp", "azp": ASSISTANT, "typ": "Bearer"}
        claims |= {
            "sub": subject,
            "scope": "lesson:read practice:use profile:read teacher:read teacher:write",
            "iat": now,
            "auth_time": now,
            "exp": now + 60,
        }
        return self._sign(claims | changed)

    def _sign(self, claims: dict[str, Any]) -> str:
        header = {"alg": "RS256", "kid": "one"}
        return jwt.encode(header, {k: v for k, v in claims.items() if v is not None}, self.signing_key)

    def _answer(self, request: httpx2.Request) -> httpx2.Response:
        if self.down:
            raise httpx2.ConnectError("refused", request=request)
        path = str(request.url).removeprefix(INTERNAL)
        if path == "/.well-known/openid-configuration":
            return httpx2.Response(200, json=self._discovery())
        if path == "/certs":
            return httpx2.Response(200, json=KeySet([self.key]).as_dict(private=False))
        if path == "/token":
            return self._token(request)
        return httpx2.Response(404)

    def _discovery(self) -> dict[str, str]:
        return {
            "issuer": self.issuer,
            "authorization_endpoint": f"{ISSUER}/auth",
            "end_session_endpoint": f"{ISSUER}/logout",
            "token_endpoint": f"{INTERNAL}/token",
            "jwks_uri": f"{INTERNAL}/certs",
        }

    def _token(self, request: httpx2.Request) -> httpx2.Response:
        form = {name: values[0] for name, values in parse_qs(request.content.decode()).items()}
        login = base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
        asked = self.codes.pop(form.get("code", ""), None)
        digest = hashlib.sha256(form.get("code_verifier", "").encode()).digest()
        challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
        if (
            asked is None
            or request.headers.get("authorization") != f"Basic {login}"
            or asked["code_challenge"] != challenge
            or asked["code_challenge_method"] != "S256"
            or asked["redirect_uri"] != form.get("redirect_uri")
        ):
            return httpx2.Response(400, json={"error": "invalid_grant"})
        now = int(time.time())
        claims: dict[str, Any] = {"iss": ISSUER, "aud": CLIENT_ID, "azp": CLIENT_ID, "sub": asked["subject"]}
        typed = now - 3600 if self.remembers and asked.get("prompt") != "login" else now
        claims |= {"nonce": asked["nonce"], "iat": now, "exp": now + 60, "auth_time": typed} | self.claims
        token = self._sign(claims)
        return httpx2.Response(
            200, json={"id_token": token, "access_token": "unused", "token_type": "Bearer"}
        )
