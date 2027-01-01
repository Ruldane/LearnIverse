"""Who can reach the process that will hold the keys, and what it can reach."""

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
FILES = ("compose.yaml", "infra/compose/checks.yaml", "infra/compose/gateway.yaml")
REAL = "infra/compose/anthropic.yaml"
KEY = "anthropic_api_key"


def _read(name: str) -> dict[str, Any]:
    told: dict[str, Any] = yaml.safe_load((ROOT / name).read_text(encoding="utf-8"))
    return told


def _without_comments(path: Path) -> str:
    lines = path.read_text(encoding="utf-8").splitlines()
    return "\n".join(line for line in lines if not line.lstrip().startswith("#"))


def _services() -> dict[str, Any]:
    told = [yaml.safe_load((ROOT / name).read_text(encoding="utf-8")) for name in FILES]
    return {name: service for file in told for name, service in file["services"].items()}


def _network(name: str) -> dict[str, Any]:
    told: dict[str, Any] = yaml.safe_load((ROOT / FILES[2]).read_text(encoding="utf-8"))
    network: dict[str, Any] = told["networks"][name]
    return network


def test_only_the_command_that_tries_it_reaches_the_gateway() -> None:
    near = {name for name, service in _services().items() if "gateway_net" in service.get("networks", [])}
    assert near == {"gateway", "probe"}


def test_the_usual_gateway_reaches_nobody_and_has_no_key() -> None:
    gateway = _services()["gateway"]
    assert gateway["networks"] == ["gateway_net"]
    assert gateway["secrets"] == ["gateway_token"]
    assert not {"ports", "volumes", "network_mode"} & gateway.keys()
    assert _network("gateway_net")["internal"] is True


def test_the_proof_is_read_by_both_ends_only() -> None:
    near = {name for name, one in _services().items() if "gateway_token" in one.get("secrets", [])}
    assert near == {"gateway", "probe"}


def test_the_key_and_the_way_out_are_for_the_gateway_only() -> None:
    """The second file changes one service, and is never taken by itself."""
    real = _read(REAL)
    assert set(real["services"]) == {"gateway"}
    assert set(real["services"]["gateway"]) == {"environment", "secrets", "networks"}
    assert (real["services"]["gateway"]["secrets"], list(real["secrets"])) == ([KEY], [KEY])
    assert real["services"]["gateway"]["networks"] == list(real["networks"]) == ["provider_net"]


def test_no_other_file_knows_the_key() -> None:
    folders = ("*.yaml", "infra/**/*.yaml", ".github/**/*.yml")
    told = {path: _without_comments(path) for one in folders for path in ROOT.glob(one)}
    assert len(told) > len(FILES)
    knows = {path.relative_to(ROOT).as_posix() for path, text in told.items() if "api_key" in text}
    assert knows == {REAL}
    assert [path.name for path, text in told.items() if "anthropic.yaml" in text] == []


def test_it_is_not_started_with_the_application() -> None:
    assert [_services()[name]["profiles"] for name in ("gateway", "probe")] == [["ai"], ["ai"]]


def test_the_application_includes_it() -> None:
    told = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))
    assert FILES[2] in told["include"]
