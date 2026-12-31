"""Apply the dependency rules to every file of the backend package."""

from collections.abc import Iterable
from graphlib import CycleError, TopologicalSorter
from pathlib import Path, PurePosixPath

from scripts.checks.boundaries.imports import Statement, read_imports
from scripts.checks.boundaries.rules import MODULE_RULES, ROOT, locate, violation
from scripts.checks.repo import Finding, error

PACKAGE_ROOT = f"apps/backend/src/{ROOT}"
CATCH_ALL = frozenset({"utils.py", "helpers.py", "service.py", "models.py", "all_agents.py"})


def check(root: Path, names: Iterable[str]) -> list[Finding]:
    findings: list[Finding] = []
    graph: dict[str, list[Statement]] = {}
    paths: dict[str, str] = {}
    for name in names:
        if not (name.startswith(f"{PACKAGE_ROOT}/") and name.endswith(".py") and (root / name).is_file()):
            continue
        module = _module_name(name)
        paths[module] = name
        findings += _placement(name, module)
        try:
            source = (root / name).read_text(encoding="utf-8")
            graph[module] = read_imports(source, module, is_package=name.endswith("/__init__.py"))
        except SyntaxError as problem:
            findings.append(error(name, f"syntax error at line {problem.lineno}"))
            continue
        findings += _violations(name, module, graph[module])
    return findings + _cycle(graph, paths)


def _module_name(name: str) -> str:
    inner = PurePosixPath(name).relative_to(PurePosixPath(PACKAGE_ROOT).parent).with_suffix("")
    parts = inner.parts[:-1] if inner.name == "__init__" else inner.parts
    return ".".join(parts)


def _placement(name: str, module: str) -> list[Finding]:
    if PurePosixPath(name).name in CATCH_ALL:
        return [error(name, "catch-all file name, name it after its responsibility")]
    place = locate(module)
    if place is None or (place.module and place.layer and place.layer not in MODULE_RULES):
        return [error(name, "file outside the known layers")]
    return []


def _violations(name: str, module: str, statements: list[Statement]) -> list[Finding]:
    findings = []
    for statement in statements:
        reasons = [reason for target in statement.targets if (reason := violation(module, target))]
        if reasons:
            findings.append(error(f"{name}:{statement.line}", reasons[0]))
    return findings


def _cycle(graph: dict[str, list[Statement]], paths: dict[str, str]) -> list[Finding]:
    edges = {
        module: {
            found
            for statement in statements
            for target in statement.targets
            if (found := _known_file(target, graph)) and found != module
        }
        for module, statements in graph.items()
    }
    try:
        TopologicalSorter(edges).prepare()
    except CycleError as problem:
        loop: list[str] = problem.args[1]
        return [error(paths[loop[0]], "import cycle: " + " -> ".join(loop))]
    return []


def _known_file(target: str, graph: dict[str, list[Statement]]) -> str | None:
    while target:
        if target in graph:
            return target
        target = target.rpartition(".")[0]
    return None
