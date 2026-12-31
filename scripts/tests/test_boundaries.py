"""Forbidden imports are refused, allowed ones are not."""

from pathlib import Path

import pytest

from scripts.checks.boundaries import PACKAGE_ROOT, check


def findings(root: Path, files: dict[str, str]) -> list[str]:
    names = []
    for name, text in files.items():
        path = root / PACKAGE_ROOT / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        names.append(f"{PACKAGE_ROOT}/{name}")
    return [f"{f.path.removeprefix(PACKAGE_ROOT + '/')}: {f.message}" for f in check(root, names)]


M = "modules/lessons"

ALLOWED = [
    ("kernel/ids.py", "import uuid"),
    (f"{M}/domain/plan.py", "from learniverse.kernel.ids import new_id"),
    (f"{M}/domain/plan.py", "from .block import Block"),
    (f"{M}/ports/store.py", "from pydantic import BaseModel"),
    (f"{M}/application/save.py", "from learniverse.modules.sources.public import Version"),
    (f"{M}/application/save.py", "from learniverse.modules.sources import public"),
    (f"{M}/application/save.py", "from learniverse.modules.lessons.ports.store import Store"),
    (f"{M}/actions/save.py", "from learniverse.actions.catalog import Action"),
    (f"{M}/adapters/sql.py", "import sqlalchemy"),
    ("transports/http/lessons.py", "from learniverse.actions.dispatcher import invoke"),
    ("transports/http/lessons.py", "import fastapi"),
    ("bootstrap/container.py", "from learniverse.modules.lessons.adapters.sql import Repo"),
    ("adapters/providers/openai/client.py", "import openai"),
    ("adapters/deepagents/factory.py", "from deepagents import create_deep_agent"),
]

FORBIDDEN = [
    ("kernel/ids.py", "from learniverse.modules.lessons.public import Lesson"),
    ("kernel/ids.py", "import pydantic"),
    (f"{M}/domain/plan.py", "import sqlalchemy"),
    (f"{M}/domain/plan.py", "from learniverse.modules.lessons.application.save import save"),
    (f"{M}/domain/plan.py", "def f():\n    import fastapi"),
    (f"{M}/application/save.py", "from learniverse.modules.sources.domain.version import Version"),
    (f"{M}/application/save.py", "from learniverse.modules.sources import domain"),
    (f"{M}/application/save.py", "from ...sources.domain.version import Version"),
    (f"{M}/application/save.py", "from learniverse.modules.lessons.adapters.sql import Repo"),
    (f"{M}/application/save.py", "import httpx"),
    (f"{M}/adapters/sql.py", "import openai"),
    (f"{M}/public.py", "from learniverse.modules.lessons.adapters.sql import Repo"),
    ("transports/http/lessons.py", "from learniverse.modules.lessons.application.save import save"),
    ("transports/mcp/register.py", "from learniverse.adapters.sql.engine import engine"),
    ("transports/mcp/register.py", "import anthropic"),
    ("ai/deep/coordinator.py", "import deepagents"),
    ("surprise/new_layer.py", "import json"),
]


@pytest.mark.parametrize(("name", "code"), ALLOWED)
def test_allowed(tmp_path: Path, name: str, code: str) -> None:
    assert findings(tmp_path, {name: code}) == []


@pytest.mark.parametrize(("name", "code"), FORBIDDEN)
def test_forbidden(tmp_path: Path, name: str, code: str) -> None:
    assert len(findings(tmp_path, {name: code})) == 1


def test_cycle_through_a_third_file(tmp_path: Path) -> None:
    base = "learniverse.modules.lessons.domain"
    result = findings(
        tmp_path,
        {
            f"{M}/domain/a.py": f"from {base}.b import x",
            f"{M}/domain/b.py": f"from {base} import c",
            f"{M}/domain/c.py": f"import {base}.a",
        },
    )
    assert len(result) == 1
    assert "cycle" in result[0]


def test_catch_all_file_name(tmp_path: Path) -> None:
    assert "catch-all" in findings(tmp_path, {f"{M}/domain/utils.py": ""})[0]


def test_syntax_error_is_reported(tmp_path: Path) -> None:
    assert "syntax" in findings(tmp_path, {f"{M}/domain/a.py": "def ("})[0]
