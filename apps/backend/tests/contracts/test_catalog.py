"""What an action must declare before it can be called, and the contracts that others rely on."""

import json
import re
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from learniverse.actions.catalog import Action, Catalog, InvalidAction
from tests.fakes.actions import CHANGE, ECHO
from tests.fakes.catalog import fake_catalog

CONTRACTS = Path("/contracts/actions")


@pytest.mark.parametrize(
    "change",
    [
        {"risk": "sensitive"},
        {"consent_purposes": frozenset({"cloud"})},
        {"cost_class": "tokens"},
        {"supports_async": True},
        {"audit_kind": "profile"},
    ],
    ids=str,
)
def test_an_action_waits_for_the_protection_it_needs(change: dict[str, Any]) -> None:
    """Declared and not enforced would look safe in every document."""
    with pytest.raises(InvalidAction, match=next(iter(change))):
        Catalog([replace(ECHO, **change)])


@pytest.mark.parametrize(
    "change",
    [
        {"name": "Echo"},
        {"name": "echo now"},
        {"name": "écho"},
        {"name": "e" * 65},
        {"version": 0},
        {"summary": " "},
        {"required_scopes": frozenset()},
    ],
    ids=str,
)
def test_an_action_without_a_clear_identity_or_right_is_refused(change: dict[str, Any]) -> None:
    with pytest.raises(InvalidAction, match=next(iter(change))):
        Catalog([replace(ECHO, **change)])


@pytest.mark.parametrize("action", [replace(CHANGE, risk="read"), replace(ECHO, risk="write")], ids=str)
def test_an_action_writes_if_and_only_if_its_requests_have_an_identifier(action: Action[Any, Any]) -> None:
    with pytest.raises(InvalidAction, match="request_id"):
        Catalog([action])
    assert list(Catalog([CHANGE, ECHO])) == [CHANGE, ECHO]


def test_two_actions_never_share_a_name() -> None:
    with pytest.raises(InvalidAction, match="twice"):
        Catalog([ECHO, replace(ECHO, version=2)])


def test_actions_are_listed_in_the_same_order_whatever_the_registration() -> None:
    other = replace(ECHO, name="another")
    assert [action.name for action in Catalog([ECHO, other])] == ["another", "echo"]


def test_no_contract_sends_the_reader_to_another_place() -> None:
    for action in fake_catalog():
        assert not {"$ref", "$defs"} & set(re.findall(r"\$\w+", json.dumps(action.contract())))


def test_a_contract_keeps_the_words_written_beside_a_shared_part() -> None:
    [choose] = [a for a in fake_catalog() if a.name == "teacher_choose"]
    assert "teacher_list" in choose.contract()["input_schema"]["properties"]["teacher"]["description"]


def test_what_stays_off_the_tools_of_an_assistant_is_a_closed_list() -> None:
    """A reason is written in docs/mcp/scope.md for each one."""
    hidden = {action.name for action in fake_catalog() if not action.agent_callable}
    assert hidden == {
        "alert_raise",
        "trouble_report",
        "view_choose",
        "view_get",
        "world_choose",
        "world_get",
    }


def test_every_contract_is_the_recorded_one() -> None:
    """A change that others can keep using: record it. Any other: raise the version, keep the old file."""
    written = {f"{action.name}.v{action.version}.json": action.contract() for action in fake_catalog()}
    recorded = {path.name: json.loads(path.read_text(encoding="utf-8")) for path in CONTRACTS.glob("*.json")}

    assert written, "an empty catalog would prove nothing"
    for name, contract in written.items():
        assert recorded.get(name) == contract, f"{name} should be:\n{json.dumps(contract, indent=2)}"
