"""Check that relative Markdown links resolve to files a fresh clone contains."""

import posixpath
import re
from collections.abc import Iterable, Iterator
from pathlib import Path, PurePosixPath

from scripts.checks.repo import Finding, error

LINK = re.compile(r"\]\(<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\)")
INLINE_CODE = re.compile(r"`[^`]*`")
HEADING = re.compile(r"^#{1,6}\s+(.*?)\s*#*$")
EXPLICIT_ANCHOR = re.compile(r'<a id="([^"]+)"')
EXTERNAL = re.compile(r"^[a-z][a-z0-9+.-]*:", re.I)


def check(root: Path, names: Iterable[str]) -> list[Finding]:
    present = {name for name in names if (root / name).is_file()}
    folders = {str(parent) for name in present for parent in PurePosixPath(name).parents}
    findings = []
    for name in sorted(present):
        if not name.endswith(".md"):
            continue
        for number, target in _links(root / name):
            if problem := _problem(root, name, target, present, folders):
                findings.append(error(f"{name}:{number}", f"{problem}: {target}"))
    return findings


def _links(path: Path) -> Iterator[tuple[int, str]]:
    for number, line in _prose(path):
        for match in LINK.finditer(INLINE_CODE.sub("", line)):
            if not EXTERNAL.match(match.group(1)):
                yield number, match.group(1)


def _prose(path: Path) -> Iterator[tuple[int, str]]:
    fence = ""
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        marker = line.lstrip()[:3]
        if marker in {"```", "~~~"} and fence in {"", marker}:
            fence = "" if fence else marker
        elif not fence:
            yield number, line


def _problem(root: Path, source: str, target: str, present: set[str], folders: set[str]) -> str | None:
    location, _, anchor = target.partition("#")
    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(source), location)) if location else source
    if resolved not in present and resolved not in folders:
        return "link to a missing or untracked file"
    if anchor and resolved.endswith(".md") and anchor not in _anchors(root / resolved):
        return "link to a missing heading"
    return None


def _anchors(path: Path) -> set[str]:
    anchors = set()
    for _, line in _prose(path):
        anchors.update(EXPLICIT_ANCHOR.findall(line))
        if match := HEADING.match(line):
            words = re.sub(r"[^\w\- ]", "", match.group(1).lower())
            anchors.add(words.replace(" ", "-"))
    return anchors
