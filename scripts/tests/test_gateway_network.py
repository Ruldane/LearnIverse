"""Who can reach the process that will hold the keys, and what it can reach."""

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
FILES = ("compose.yaml", "infra/compose/checks.yaml", "infra/compose/gateway.yaml")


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


def test_the_gateway_reaches_nobody_and_reads_no_secret() -> None:
    gateway = _services()["gateway"]
    assert gateway["networks"] == ["gateway_net"]
    assert not {"secrets", "ports", "volumes", "network_mode"} & gateway.keys()
    assert _network("gateway_net")["internal"] is True


def test_it_is_not_started_with_the_application() -> None:
    assert [_services()[name]["profiles"] for name in ("gateway", "probe")] == [["ai"], ["ai"]]


def test_the_application_includes_it() -> None:
    told = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))
    assert FILES[2] in told["include"]
