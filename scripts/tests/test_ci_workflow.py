"""GitHub runs the documented commands, all of them, and nothing else decides whether a change is good."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "checks.yml"
DOCUMENTS = ("docs/runbooks/fresh-clone.md", "docs/quality/checks.md")


def _workflow() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def _commands(text: str) -> set[str]:
    return {line for line in text.splitlines() if line.startswith("docker compose")}


def _documented() -> set[str]:
    blocks = [
        block
        for name in DOCUMENTS
        for block in re.findall(r"```bash\n(.*?)```", (ROOT / name).read_text(encoding="utf-8"), re.DOTALL)
    ]
    return _commands("\n".join(blocks))


def _executed() -> set[str]:
    return _commands(re.sub(r"(?m)^\s*(- )?(run: )?", "", _workflow()))


def test_the_workflow_runs_exactly_the_documented_commands() -> None:
    assert _executed() == _documented()


def test_an_agent_starts_a_clone_with_commands_that_are_executed_here() -> None:
    steps = re.search(r"```bash\n(.*?)```", (ROOT / "AGENTS.md").read_text(encoding="utf-8"), re.DOTALL)
    assert steps
    told = {line.strip() for line in steps[1].strip().splitlines()}
    assert len(told) == 2
    assert told <= _executed()


def test_every_docker_command_of_the_workflow_is_compared() -> None:
    assert _workflow().count("docker ") == len(
        re.findall(r"(?m)^\s*(?:- )?(?:run: )?docker compose ", _workflow())
    )


def test_actions_are_pinned_by_commit() -> None:
    used = re.findall(r"uses:\s*(\S+)", _workflow())
    assert used
    assert [name for name in used if not re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", name)] == []


def test_the_workflow_can_only_read_and_receives_no_secret() -> None:
    text = _workflow()
    assert re.findall(r"permissions:.*\n?.*", text) == ["permissions:\n  contents: read"]
    assert "persist-credentials: false" in text
    assert not re.search(r"\bsecrets\b|github\.token|GITHUB_TOKEN|pull_request_target", text)


def test_no_failure_is_hidden() -> None:
    assert not re.search(r"continue-on-error|\|\|", _workflow())
