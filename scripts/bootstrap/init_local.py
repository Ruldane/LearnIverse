"""Create the local settings and passwords that are missing. Existing values are never changed."""

import os
import secrets
from pathlib import Path

# Passwords of local services only. Provider keys are typed by the operator, never generated.
LOCAL_SECRETS = (
    "postgres_admin_password",
    "postgres_owner_password",
    "postgres_app_password",
    "postgres_worker_password",
    "postgres_identity_password",
    "identity_admin_password",
    "identity_client_secret",
    "identity_demo_password",
    "session_key",
    "gateway_token",
)


def init_local(root: Path) -> list[str]:
    """Return a report that names files and settings, never their values."""
    example = root / ".env.example"
    if not example.is_file():
        raise SystemExit("Cannot find .env.example. Run this command from the repository root.")
    return [_settings(root / ".env", example), *_passwords(root / ".secrets")]


def _settings(target: Path, example: Path) -> str:
    template = example.read_text(encoding="utf-8")
    if not target.exists():
        _write(target, template, 0o644)
        return "created .env from .env.example"
    missing = sorted(_keys(template) - _keys(target.read_text(encoding="utf-8")))
    if missing:
        return f"kept .env. New settings to add by hand: {', '.join(missing)}"
    return "kept .env"


def _keys(text: str) -> set[str]:
    lines = (line.strip() for line in text.splitlines())
    return {line.partition("=")[0].strip() for line in lines if "=" in line and not line.startswith("#")}


def _passwords(folder: Path) -> list[str]:
    folder.mkdir(mode=0o700, exist_ok=True)
    folder.chmod(0o700)
    report = []
    for name in LOCAL_SECRETS:
        path = folder / name
        # An empty file is the trace of an interrupted run, not a password.
        if path.is_file() and path.read_bytes().strip():
            report.append(f"kept .secrets/{name}")
            continue
        # Readable by all inside a folder closed to other host users: Compose mounts the file alone,
        # with host permissions, into services that run under different user ids.
        _write(path, secrets.token_urlsafe(32), 0o444)
        report.append(f"created .secrets/{name}")
    return report


def _write(path: Path, text: str, mode: int) -> None:
    """Appear complete or not at all: an interruption leaves only the temporary file."""
    temporary = path.with_name(f"{path.name}.tmp")
    temporary.unlink(missing_ok=True)
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(text)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.chmod(mode)
    temporary.replace(path)
