"""Reject maintained files that are too long, unreadable or disguised."""

from collections.abc import Iterable
from pathlib import Path, PurePosixPath

from scripts.checks.repo import Finding, error, warning

WARN_ABOVE = 300
MAX_LINES = 400
MAX_BYTES = 100_000

# Exact paths of files written by a package manager. A folder is never exempt.
LOCKFILES = frozenset(
    {
        "pnpm-lock.yaml",
        "apps/backend/uv.lock",
        "apps/encoder/uv.lock",
        "apps/extractor/uv.lock",
        "apps/fetcher/uv.lock",
        "apps/listener/uv.lock",
        "apps/speaker/uv.lock",
        "infra/checks/requirements.txt",
    }
)
BINARY_SUFFIXES = frozenset({".png", ".jpg", ".webp", ".ico", ".woff2", ".pdf", ".mp3", ".wav"})


def check(root: Path, names: Iterable[str]) -> list[Finding]:
    findings = (_inspect(root / name, name) for name in names if name not in LOCKFILES)
    return [finding for finding in findings if finding is not None]


def _inspect(path: Path, name: str) -> Finding | None:
    if path.is_symlink():
        return error(name, "symbolic link is not allowed")
    if not path.is_file():
        return None
    data = path.read_bytes()
    if b"\x00" in data[:8192]:
        known = PurePosixPath(name).suffix.lower() in BINARY_SUFFIXES
        return None if known else error(name, "binary file with an extension that is not allowed")
    return _inspect_text(name, data)


def _inspect_text(name: str, data: bytes) -> Finding | None:
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return error(name, "source is not valid UTF-8")
    if len(data) > MAX_BYTES:
        return error(name, f"{len(data)} bytes, maximum {MAX_BYTES}")
    lines = len(data.splitlines())
    if lines > MAX_LINES:
        return error(name, f"{lines} lines, maximum {MAX_LINES}. Split by responsibility")
    if lines > WARN_ABOVE:
        return warning(name, f"{lines} lines, plan a split before {MAX_LINES}")
    return None
