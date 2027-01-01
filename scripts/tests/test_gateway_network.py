"""Who can reach the process that will hold the keys, and what it can reach."""

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
FILES = (
    "compose.yaml",
    "infra/compose/checks.yaml",
    "infra/compose/gateway.yaml",
    "infra/compose/fetcher.yaml",
)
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


def test_only_the_worker_and_the_command_that_tries_it_reach_the_gateway() -> None:
    near = {name for name, service in _services().items() if "gateway_net" in service.get("networks", [])}
    assert near == {"gateway", "probe", "worker"}


def test_the_usual_gateway_reaches_nobody_and_has_no_key() -> None:
    gateway = _services()["gateway"]
    assert gateway["networks"] == ["gateway_net"]
    assert gateway["secrets"] == ["gateway_token"]
    assert not {"ports", "volumes", "network_mode"} & gateway.keys()
    assert _network("gateway_net")["internal"] is True


def test_the_proof_is_read_by_who_asks_and_who_answers_only() -> None:
    near = {name for name, one in _services().items() if "gateway_token" in one.get("secrets", [])}
    assert near == {"gateway", "probe", "worker"}


def test_the_key_and_the_way_out_are_for_the_gateway_only() -> None:
    """The second file changes one service, tells its name to another, and is never taken by itself."""
    real = _read(REAL)
    assert set(real["services"]) == {"gateway", "api"}
    assert real["services"]["api"] == {"environment": {"AI_PROVIDER": "anthropic"}}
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


def test_it_starts_with_the_application_and_its_trial_does_not() -> None:
    assert [_services()[name].get("profiles") for name in ("gateway", "probe")] == [None, ["tools"]]


def test_the_worker_has_two_ceilings_and_no_other_word_about_a_provider() -> None:
    """The same ones as in the example of the settings."""
    worker = _services()["worker"]["environment"]
    told = {name: value for name, value in worker.items() if name.startswith(("AI_", "ANTHROPIC", "OPENAI"))}
    example = dict(
        line.split("=", 1)
        for line in (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()
        if line.startswith("AI_CENTS")
    )
    assert example == {"AI_CENTS_A_DAY_FOR_A_FAMILY": "30", "AI_CENTS_A_DAY_FOR_ALL": "100"}
    assert told == {name: f"${{{name}:-{value}}}" for name, value in example.items()}


def test_an_adult_reads_the_name_of_who_really_receives() -> None:
    """The gateway refuses a page for another one, so a difference here stops every lesson with a page."""
    for services in (_services(), _read(REAL)["services"]):
        told = [services[name]["environment"]["AI_PROVIDER"] for name in ("api", "gateway")]
        assert told[0] == told[1]


def test_the_application_includes_it() -> None:
    told = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))
    assert FILES[2] in told["include"]
