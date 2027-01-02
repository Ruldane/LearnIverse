"""Single entry point of the repository checks, for humans, agents and CI."""

import argparse
import subprocess
import sys
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path

from scripts.checks import agent_assets, boundaries, doc_links, file_size
from scripts.checks.repo import Finding, has_errors, list_paths

ROOT = Path(__file__).resolve().parents[2]
Check = Callable[[Path, Iterable[str]], list[Finding]]

# name: (check, folder prefix it applies to, description)
FILE_CHECKS: dict[str, tuple[Check, str, str]] = {
    "lines": (file_size.check, "", "size, encoding and type of every maintained file"),
    "links": (doc_links.check, "", "relative links and headings in Markdown"),
    "assets": (agent_assets.check, "", "skills, agents and entry files"),
    "boundaries": (boundaries.check, f"{boundaries.PACKAGE_ROOT}/", "backend dependency rules"),
}
PYTHON = (
    "scripts",
    "apps/backend",
    "apps/extractor",
    "apps/encoder",
    "apps/fetcher",
    "apps/listener",
    "apps/speaker",
)
TOOL_CHECKS: dict[str, tuple[list[str], str]] = {
    "format": (["ruff", "format", "--check", *PYTHON], "Python formatting"),
    "lint": (["ruff", "check", *PYTHON], "Python lint"),
    "types": (["mypy"], "Python types"),
    "unit": ([sys.executable, "-m", "pytest"], "tests of the tooling"),
}


def main(arguments: Sequence[str], root: Path = ROOT, supplied: str | None = None) -> int:
    choices = [*FILE_CHECKS, *TOOL_CHECKS]
    options = _parser(choices).parse_args(arguments)
    if options.paths_from_stdin:
        supplied = sys.stdin.read()
    selected = choices if options.name == "all" else [options.name]
    paths = list_paths(root, supplied)
    if not paths:
        print("error: no file found, nothing was checked")
        return 1
    failed = [name for name in selected if not _run(name, root, paths)]
    print(f"failed: {', '.join(failed)}" if failed else "all checks passed")
    return int(bool(failed))


def _parser(choices: list[str]) -> argparse.ArgumentParser:
    lines = [f"  {name:<11}{entry[-1]}" for name, entry in {**FILE_CHECKS, **TOOL_CHECKS}.items()]
    parser = argparse.ArgumentParser(
        prog="checks",
        epilog="checks:\n" + "\n".join(lines),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("name", choices=["all", *choices], help="check to run")
    parser.add_argument("--paths-from-stdin", action="store_true", help="file list made by Git on the host")
    return parser


def _run(name: str, root: Path, paths: list[str]) -> bool:
    if name in TOOL_CHECKS:
        passed = subprocess.run(TOOL_CHECKS[name][0], cwd=root, check=False).returncode == 0
        print(f"{'ok' if passed else 'FAILED'} {name}", flush=True)
        return passed
    check, prefix, _ = FILE_CHECKS[name]
    scope = [path for path in paths if path.startswith(prefix)]
    findings = check(root, scope)
    for finding in findings:
        print(finding)
    passed = not has_errors(findings)
    detail = f"{len(scope)} files" if scope else "nothing to check yet"
    print(f"{'ok' if passed else 'FAILED'} {name} ({detail})", flush=True)
    return passed


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
