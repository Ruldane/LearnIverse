"""What an action must declare before it can be called, and the contracts that others rely on."""

import json
import re
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from learniverse.actions.catalog import Catalog, InvalidAction
from learniverse.bootstrap.catalog import create_catalog
from tests.fakes.actions import ECHO
from tests.fakes.chosen import SameTeacher
from tests.fakes.profiles import EveryProfile
from tests.fakes.starts import SameStart

CONTRACTS = Path("/contracts/actions")


@pytest.mark.parametrize(
    "change",
    [
        {"risk": "write"},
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


def test_two_actions_never_share_a_name() -> None:
    with pytest.raises(InvalidAction, match="twice"):
        Catalog([ECHO, replace(ECHO, version=2)])


def test_actions_are_listed_in_the_same_order_whatever_the_registration() -> None:
    other = replace(ECHO, name="another")
    assert [action.name for action in Catalog([ECHO, other])] == ["another", "echo"]


def test_no_contract_sends_the_reader_to_another_place() -> None:
    for action in create_catalog(EveryProfile(), SameStart(), SameTeacher()):
        assert not {"$ref", "$defs"} & set(re.findall(r"\$\w+", json.dumps(action.contract())))


def test_every_contract_is_the_recorded_one() -> None:
    """A change that others can keep using: record it. Any other: raise the version, keep the old file."""
    written = {
        f"{action.name}.v{action.version}.json": action.contract()
        for action in create_catalog(EveryProfile(), SameStart(), SameTeacher())
    }
    recorded = {path.name: json.loads(path.read_text(encoding="utf-8")) for path in CONTRACTS.glob("*.json")}

    assert written, "an empty catalog would prove nothing"
    for name, contract in written.items():
        assert recorded.get(name) == contract, f"{name} should be:\n{json.dumps(contract, indent=2)}"
