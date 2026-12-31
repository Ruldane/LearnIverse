"""Where the sign-in service is, seen by a browser and seen by this process."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class OidcSettings:
    public_url: str
    # The name of the service in every token. A browser can open it, this process cannot.
    issuer: str
    # The address that this process calls instead.
    internal_url: str
    client_id: str
    client_secret: str = field(repr=False)

    @property
    def redirect_uri(self) -> str:
        return f"{self.public_url}/api/v1/auth/callback"


def oidc_settings(environ: Mapping[str, str]) -> OidcSettings:
    try:
        public_url = environ["PUBLIC_URL"].rstrip("/")
        path, internal = environ["OIDC_ISSUER_PATH"], environ["OIDC_INTERNAL_ORIGIN"]
        client_id, secret_file = environ["OIDC_CLIENT_ID"], environ["OIDC_CLIENT_SECRET_FILE"]
    except KeyError as missing:
        raise SystemExit(f"Missing setting: {missing.args[0]}") from None
    secret = Path(secret_file).read_text(encoding="utf-8").strip()
    if not secret:
        raise SystemExit(f"The secret file is empty: {secret_file}")
    return OidcSettings(public_url, f"{public_url}{path}", f"{internal}{path}", client_id, secret)
