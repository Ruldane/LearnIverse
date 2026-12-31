"""How the API finds the sign-in service, and what it says when a setting is missing."""

from pathlib import Path

import pytest

from learniverse.adapters.oidc.settings import oidc_settings


def settings(folder: Path, secret: str = "synthetic\n") -> dict[str, str]:
    file = folder / "secret"
    file.write_text(secret, encoding="utf-8")
    return {
        "PUBLIC_URL": "http://127.0.0.1:8088/",
        "OIDC_ISSUER_PATH": "/identity/realms/learniverse",
        "OIDC_INTERNAL_ORIGIN": "http://identity:8080",
        "OIDC_CLIENT_ID": "learniverse-web",
        "OIDC_CLIENT_SECRET_FILE": str(file),
    }


def test_one_issuer_has_a_public_name_and_an_internal_address(tmp_path: Path) -> None:
    oidc = oidc_settings(settings(tmp_path))

    assert oidc.issuer == "http://127.0.0.1:8088/identity/realms/learniverse"
    assert oidc.internal_url == "http://identity:8080/identity/realms/learniverse"
    assert oidc.redirect_uri == "http://127.0.0.1:8088/api/v1/auth/callback"
    assert oidc.client_secret == "synthetic"
    assert "synthetic" not in repr(oidc)


@pytest.mark.parametrize(
    "name",
    ["PUBLIC_URL", "OIDC_ISSUER_PATH", "OIDC_INTERNAL_ORIGIN", "OIDC_CLIENT_ID", "OIDC_CLIENT_SECRET_FILE"],
)
def test_a_missing_setting_is_named(tmp_path: Path, name: str) -> None:
    incomplete = settings(tmp_path)
    del incomplete[name]

    with pytest.raises(SystemExit, match=name):
        oidc_settings(incomplete)


def test_an_empty_secret_file_is_refused(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="empty"):
        oidc_settings(settings(tmp_path, secret="\n"))
