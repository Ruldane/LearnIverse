"""Skills, agents and entry files keep the shape that agents rely on."""

from pathlib import Path

import pytest

from scripts.checks.agent_assets import AGENT_SECTIONS, CATALOG, ENTRY_NEEDLES, SKILL_SECTIONS, check


def skill(name: str = "small-diff", description: str = "Use when a diff is ready.", body: str = "") -> str:
    sections = body or "\n".join(f"{section}\n\ntext\n" for section in SKILL_SECTIONS)
    return f"---\nname: {name}\ndescription: {description}\n---\n\n{sections}"


def agent(name: str = "reviewer", tools: str = "Read, Grep", extra: str = "", body: str = "") -> str:
    sections = body or "\n".join(
        f"{s}\n\n{'None.' if s == '## Write scope' else 'text'}\n" for s in AGENT_SECTIONS
    )
    header = f"name: {name}\ndescription: Reviews.\ntools: {tools}\n{extra}"
    return f"---\n{header}---\n\n{sections}"


@pytest.fixture
def repo(tmp_path: Path) -> dict[str, str]:
    needles = " ".join(ENTRY_NEEDLES)
    return {
        "AGENTS.md": needles,
        "CLAUDE.md": "@AGENTS.md",
        ".github/copilot-instructions.md": needles,
        CATALOG: "`small-diff` `reviewer`",
        ".claude/skills/small-diff/SKILL.md": skill(),
        ".claude/agents/reviewer.md": agent(extra="skills:\n  - small-diff\n"),
    }


def problems(root: Path, files: dict[str, str]) -> list[str]:
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    return [f.message for f in check(root, list(files))]


def test_valid_assets(tmp_path: Path, repo: dict[str, str]) -> None:
    assert problems(tmp_path, repo) == []


SKILL = ".claude/skills/small-diff/SKILL.md"
AGENT = ".claude/agents/reviewer.md"


@pytest.mark.parametrize(
    ("path", "text", "expected"),
    [
        (SKILL, skill(name="other"), "name"),
        (SKILL, skill(description="Reviews a diff."), "Use when"),
        (SKILL, skill(body="## Steps\n"), "section"),
        (SKILL, "no header", "header"),
        (SKILL, "---\nname: [broken\n---\n", "header"),
        (AGENT, agent(name="other"), "name"),
        (AGENT, agent(body="## Responsibility\n"), "section"),
        (AGENT, agent(extra="skills: [ghost]\n"), "ghost"),
        (AGENT, "---\nname: reviewer\ndescription: Reviews.\n---\n" + "\n".join(AGENT_SECTIONS), "tools"),
        (CATALOG, "`reviewer`", "catalog"),
        ("AGENTS.md", "nothing", "invariant"),
        (".github/copilot-instructions.md", "nothing", "invariant"),
        ("CLAUDE.md", "own rules", "@AGENTS.md"),
    ],
)
def test_invalid_assets(tmp_path: Path, repo: dict[str, str], path: str, text: str, expected: str) -> None:
    result = problems(tmp_path, repo | {path: text})
    assert result
    assert expected in result[0]


@pytest.mark.parametrize(("tools", "scope"), [("Read, Edit", "None."), ("Read", "- `apps/`")])
def test_write_scope_matches_the_tools(tmp_path: Path, repo: dict[str, str], tools: str, scope: str) -> None:
    body = "\n".join(f"{s}\n\n{scope if s == '## Write scope' else 'text'}\n" for s in AGENT_SECTIONS)
    assert "Write scope" in problems(tmp_path, repo | {AGENT: agent(tools=tools, body=body)})[0]


def test_missing_entry_file(tmp_path: Path, repo: dict[str, str]) -> None:
    del repo["CLAUDE.md"]
    assert "missing" in problems(tmp_path, repo)[0]
