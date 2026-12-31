"""Read the imports of one Python file as absolute dotted names."""

import ast
from dataclasses import dataclass


@dataclass(frozen=True)
class Statement:
    line: int
    targets: tuple[str, ...]


def read_imports(source: str, module: str, *, is_package: bool) -> list[Statement]:
    """`from a.b import c` yields `a.b.c`: c may be a module, and the layer is read from the name."""
    package = module if is_package else module.rpartition(".")[0]
    statements = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            statements.append(Statement(node.lineno, tuple(alias.name for alias in node.names)))
        elif isinstance(node, ast.ImportFrom):
            base = _absolute(node, package)
            statements.append(Statement(node.lineno, tuple(f"{base}.{alias.name}" for alias in node.names)))
    return statements


def _absolute(node: ast.ImportFrom, package: str) -> str:
    if node.level == 0:
        return node.module or ""
    parts = package.split(".")
    parents = parts[: len(parts) - node.level + 1]
    return ".".join([*parents, node.module] if node.module else parents)
