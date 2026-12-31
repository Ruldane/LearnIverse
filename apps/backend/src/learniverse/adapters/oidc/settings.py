"""Where the sign-in service is, seen by a browser and seen by this process."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class IssuerSettings:
    """Enough to check a token. A process that signs nobody in needs no secret."""

    public_url: str
    # The name of the service in every token. A browser can open it, this process cannot.
    issuer: str
    # The address that this process calls instead.
    internal_url: str


@dataclass(frozen=True)
class OidcSettings(IssuerSettings):
    client_id: str
    client_secret: str = field(repr=False)

    @property
    def redirect_uri(self) -> str:
        return f"{self.public_url}/api/v1/auth/callback"


def issuer_settings(environ: Mapping[str, str]) -> IssuerSettings:
    public_url = _read(environ, "PUBLIC_URL").rstrip("/")
    path, internal = _read(environ, "OIDC_ISSUER_PATH"), _read(environ, "OIDC_INTERNAL_ORIGIN")
    return IssuerSettings(public_url, f"{public_url}{path}", f"{internal}{path}")


def oidc_settings(environ: Mapping[str, str]) -> OidcSettings:
    issuer = issuer_settings(environ)
    client_id, secret_file = _read(environ, "OIDC_CLIENT_ID"), _read(environ, "OIDC_CLIENT_SECRET_FILE")
    secret = Path(secret_file).read_text(encoding="utf-8").strip()
    if not secret:
        raise SystemExit(f"The secret file is empty: {secret_file}")
    return OidcSettings(issuer.public_url, issuer.issuer, issuer.internal_url, client_id, secret)


def _read(environ: Mapping[str, str], name: str) -> str:
    if name not in environ:
        raise SystemExit(f"Missing setting: {name}")
    return environ[name]
