"""The door to the web is closed twice in the usual installation, and one file opens it for one process."""

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
USUAL, OPEN = "infra/compose/fetcher.yaml", "infra/compose/research.yaml"


def _read(name: str) -> dict[str, Any]:
    told: dict[str, Any] = yaml.safe_load((ROOT / name).read_text(encoding="utf-8"))
    return told


def test_the_usual_fetcher_is_closed_and_has_nothing_to_lose() -> None:
    told = _read(USUAL)
    fetcher = told["services"]["fetcher"]
    assert fetcher["environment"] == {"WAY_OUT": "closed"}
    assert fetcher["networks"] == ["web_net"]
    assert told["networks"]["web_net"]["internal"] is True
    assert not {"ports", "volumes", "network_mode", "secrets", "env_file", "extra_hosts"} & fetcher.keys()
    assert (fetcher["read_only"], fetcher["cap_drop"]) == (True, ["ALL"])
    assert USUAL in _read("compose.yaml")["include"]


def test_only_the_worker_shares_its_network() -> None:
    """It reads the door of the family first. Nobody else can ask for an address."""
    files = [ROOT / "compose.yaml", *(ROOT / "infra/compose").glob("*.yaml")]
    named = [
        path.relative_to(ROOT).as_posix() for path in files if "web_net" in path.read_text(encoding="utf-8")
    ]
    assert sorted(named) == ["compose.yaml", USUAL]
    near = {
        name
        for path in named
        for name, service in _read(path)["services"].items()
        if "web_net" in service.get("networks", [])
    }
    assert near == {"fetcher", "worker"}


def test_the_second_file_opens_one_process_and_nothing_else() -> None:
    told = _read(OPEN)
    assert told["services"] == {"fetcher": {"environment": {"WAY_OUT": "open"}, "networks": ["web_out"]}}
    assert list(told["networks"]) == ["web_out"]


def test_nobody_else_is_on_its_way_out_and_no_file_opens_it_by_itself() -> None:
    lines = {}
    for path in [
        path for one in ("*.yaml", "infra/**/*.yaml", ".github/**/*.yml") for path in ROOT.glob(one)
    ]:
        told = path.read_text(encoding="utf-8").splitlines()
        lines[path.relative_to(ROOT).as_posix()] = [
            line for line in told if not line.lstrip().startswith("#")
        ]
    assert {name for name, told in lines.items() if any("web_out" in line for line in told)} == {OPEN}
    assert [name for name, told in lines.items() if any("research.yaml" in line for line in told)] == []


def test_every_range_of_addresses_is_different() -> None:
    """Two that are the same stop the start of the application."""
    told = [
        line.split(":-")[1].split("}")[0]
        for path in [ROOT / "compose.yaml", *(ROOT / "infra/compose").glob("*.yaml")]
        for line in path.read_text(encoding="utf-8").splitlines()
        if "SUBNET:-" in line
    ]
    assert len(told) == len(set(told)) > 9
