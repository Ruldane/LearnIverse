"""What is read aloud and what a child says stay on the computer: one process asks, and nothing goes out."""

from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


def _read(name: str) -> dict[str, Any]:
    told: dict[str, Any] = yaml.safe_load((ROOT / name).read_text(encoding="utf-8"))
    return told


@pytest.mark.parametrize("name", ["speaker", "listener"])
def test_they_have_no_way_out_and_nothing_to_lose(name: str) -> None:
    there = f"infra/compose/{name}.yaml"
    service = _read(there)["services"][name]
    assert service["networks"] == ["voice_net"]
    nothing = {"ports", "volumes", "network_mode", "secrets", "env_file", "environment", "extra_hosts"}
    assert not nothing & service.keys()
    assert (service["read_only"], service["cap_drop"]) == (True, ["ALL"])
    assert there in _read("compose.yaml")["include"]


def test_their_network_is_closed_and_only_the_api_shares_it() -> None:
    assert _read("infra/compose/speaker.yaml")["networks"]["voice_net"]["internal"] is True
    files = [ROOT / "compose.yaml", *(ROOT / "infra/compose").glob("*.yaml")]
    named = [
        path.relative_to(ROOT).as_posix() for path in files if "voice_net" in path.read_text(encoding="utf-8")
    ]
    near = {
        name
        for path in named
        for name, service in _read(path)["services"].items()
        if "voice_net" in service.get("networks", [])
    }
    assert near == {"speaker", "listener", "api"}
