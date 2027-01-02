"""What is read aloud stays on the computer: who speaks has no way out, and one process asks it."""

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
SPEAKER = "infra/compose/speaker.yaml"


def _read(name: str) -> dict[str, Any]:
    told: dict[str, Any] = yaml.safe_load((ROOT / name).read_text(encoding="utf-8"))
    return told


def test_the_speaker_has_no_way_out_and_nothing_to_lose() -> None:
    told = _read(SPEAKER)
    speaker = told["services"]["speaker"]
    assert speaker["networks"] == ["voice_net"]
    assert told["networks"]["voice_net"]["internal"] is True
    nothing = {"ports", "volumes", "network_mode", "secrets", "env_file", "environment", "extra_hosts"}
    assert not nothing & speaker.keys()
    assert (speaker["read_only"], speaker["cap_drop"]) == (True, ["ALL"])
    assert SPEAKER in _read("compose.yaml")["include"]


def test_only_the_api_shares_its_network() -> None:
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
    assert near == {"speaker", "api"}
