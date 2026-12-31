"""Check the skills, the agents and the entry files that coding agents load."""

import re
from collections.abc import Iterable
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

from scripts.checks.repo import Finding, error

CATALOG = "docs/quality/skills-and-agents.md"
SKILL_SECTIONS = ("## Inputs", "## Steps", "## Output", "## Failure scenario")
AGENT_SECTIONS = (
    "## Responsibility",
    "## Read first",
    "## Input contract",
    "## Write scope",
    "## Output contract",
    "## Acceptance",
)
# Each invariant must be visible in the files a client may load alone.
ENTRY_NEEDLES = ("400", "catalog", "MCP", "synthetic", "docs/status.md", ".claude/skills")
ENTRY_FILES = ("AGENTS.md", ".github/copilot-instructions.md")
WRITE_TOOLS = frozenset({"Write", "Edit", "NotebookEdit"})
HEADER = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", re.S)


def check(root: Path, names: Iterable[str]) -> list[Finding]:
    present = {name for name in names if (root / name).is_file()}
    skills = sorted(n for n in present if re.fullmatch(r"\.claude/skills/[^/]+/SKILL\.md", n))
    agents = sorted(n for n in present if re.fullmatch(r"\.claude/agents/[^/]+\.md", n))
    skill_names = {PurePosixPath(name).parent.name for name in skills}
    findings: list[Finding] = []
    for name in skills:
        findings += _skill(name, _read(root / name))
    for name in agents:
        findings += _agent(name, _read(root / name), skill_names)
    listed = skill_names | {PurePosixPath(name).stem for name in agents}
    return findings + _catalog(root, present, listed) + _entry_files(root, present)


def _read(path: Path) -> tuple[dict[str, Any], str] | None:
    match = HEADER.match(path.read_text(encoding="utf-8"))
    if match is None:
        return None
    try:
        header = yaml.safe_load(match.group(1))
    except yaml.YAMLError:
        return None
    return (header, match.group(2)) if isinstance(header, dict) else None


def _skill(name: str, content: tuple[dict[str, Any], str] | None) -> list[Finding]:
    if content is None:
        return [error(name, "missing or invalid header")]
    header, body = content
    findings = _identity(name, header, PurePosixPath(name).parent.name)
    if not str(header.get("description", "")).startswith("Use when"):
        findings.append(error(name, 'description must start with "Use when" and state the trigger'))
    return findings + _sections(name, body, SKILL_SECTIONS)


def _agent(name: str, content: tuple[dict[str, Any], str] | None, skills: set[str]) -> list[Finding]:
    if content is None:
        return [error(name, "missing or invalid header")]
    header, body = content
    findings = _identity(name, header, PurePosixPath(name).stem)
    if not header.get("tools"):
        findings.append(error(name, "tools must be listed, an agent never inherits every tool"))
    findings += [
        error(name, f"unknown project skill {skill}")
        for skill in header.get("skills") or []
        if skill not in skills
    ]
    if missing := _sections(name, body, AGENT_SECTIONS):
        return findings + missing
    scope = body.split("## Write scope", 1)[1].split("\n## ", 1)[0].strip()
    can_write = bool(WRITE_TOOLS & {tool.strip() for tool in str(header.get("tools", "")).split(",")})
    if can_write == scope.startswith("None"):
        findings.append(error(name, "Write scope and tools disagree"))
    return findings


def _identity(name: str, header: dict[str, Any], expected: str) -> list[Finding]:
    findings = []
    if header.get("name") != expected:
        findings.append(error(name, f"name must be {expected}"))
    if not header.get("description"):
        findings.append(error(name, "description is missing"))
    return findings


def _sections(name: str, body: str, wanted: tuple[str, ...]) -> list[Finding]:
    lines = {line.strip() for line in body.splitlines()}
    return [error(name, f"missing section {section}") for section in wanted if section not in lines]


def _catalog(root: Path, present: set[str], listed: set[str]) -> list[Finding]:
    text = (root / CATALOG).read_text(encoding="utf-8") if CATALOG in present else ""
    return [
        error(CATALOG, f"{item} is not in the catalog") for item in sorted(listed) if f"`{item}`" not in text
    ]


def _entry_files(root: Path, present: set[str]) -> list[Finding]:
    findings = []
    for name in ENTRY_FILES:
        text = (root / name).read_text(encoding="utf-8").lower() if name in present else ""
        findings += [
            error(name, f"shared invariant not stated: {needle}")
            for needle in ENTRY_NEEDLES
            if needle.lower() not in text
        ]
    if "CLAUDE.md" not in present:
        return [*findings, error("CLAUDE.md", "entry file is missing")]
    if "@AGENTS.md" not in (root / "CLAUDE.md").read_text(encoding="utf-8"):
        findings.append(error("CLAUDE.md", "must import @AGENTS.md"))
    return findings
