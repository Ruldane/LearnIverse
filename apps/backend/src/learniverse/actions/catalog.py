"""The closed list of what a page, an MCP client or the tutor can ask for."""

import re
from collections.abc import Awaitable, Callable, Iterable, Iterator
from dataclasses import dataclass
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from learniverse.kernel.access import Actor

type Scope = Literal[
    "alert:raise",
    "lesson:read",
    "practice:use",
    "profile:read",
    "teacher:read",
    "teacher:write",
    "trouble:report",
    "view:read",
    "view:write",
    "world:read",
    "world:write",
]

# The narrowest rule of the channels: MCP clients and model providers both accept it.
NAME = re.compile(r"[a-z][a-z0-9_]{0,63}")
# What the dispatcher can guarantee today. Write the protection first, then widen this.
ENFORCED: dict[str, tuple[object, ...]] = {
    "risk": ("read", "write"),
    "consent_purposes": (frozenset(),),
    "cost_class": ("free",),
    "supports_async": (False,),
    "audit_kind": ("none",),
}


class Contract(BaseModel):
    """What enters or leaves an action. An unknown field is an error, never ignored.

    The text under each class is public: MCP clients and models read it in the schema.
    """

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, revalidate_instances="always")


class Change(Contract):
    """The input of an action that writes. The dispatcher makes it once, see ADR 0017."""

    request_id: UUID = Field(
        description="A new random UUID for each new wish. The same one only to send the same request again."
    )


class InvalidAction(Exception):
    """A mistake of a developer, found when the process starts."""


@dataclass(frozen=True, kw_only=True)
class Action[Asked: Contract, Given: Contract]:
    """No default: whoever adds an action answers each question."""

    name: str
    version: int
    summary: str
    input_model: type[Asked]
    output_model: type[Given]
    required_scopes: frozenset[Scope]
    risk: Literal["read", "write", "sensitive"]
    consent_purposes: frozenset[str]
    cost_class: str
    supports_async: bool
    audit_kind: str
    agent_callable: bool
    handler: Callable[[Actor, Asked], Awaitable[Given]]

    def contract(self) -> dict[str, Any]:
        """What others rely on, in JSON types. The recorded copy is in `contracts/actions/`."""
        return {
            "name": self.name,
            "version": self.version,
            "summary": self.summary,
            "input_schema": _flat(self.input_model.model_json_schema(mode="validation")),
            "output_schema": _flat(self.output_model.model_json_schema(mode="serialization")),
            "required_scopes": sorted(self.required_scopes),
            "risk": self.risk,
            "consent_purposes": sorted(self.consent_purposes),
            "cost_class": self.cost_class,
            "supports_async": self.supports_async,
            "audit_kind": self.audit_kind,
            "agent_callable": self.agent_callable,
        }


class Catalog:
    """Built by hand when the process starts. Nothing is discovered."""

    def __init__(self, actions: Iterable[Action[Any, Any]]) -> None:
        self._actions: dict[str, Action[Any, Any]] = {}
        for action in actions:
            _check(action)
            if action.name in self._actions:
                raise InvalidAction(f"{action.name}: declared twice")
            self._actions[action.name] = action

    def __iter__(self) -> Iterator[Action[Any, Any]]:
        return iter(sorted(self._actions.values(), key=lambda action: action.name))

    def find(self, name: str) -> Action[Any, Any] | None:
        return self._actions.get(name)


def _flat(schema: dict[str, Any]) -> dict[str, Any]:
    """Each part written where it is used: some clients cannot follow a reference."""
    parts = schema.pop("$defs", {})

    def written(value: Any) -> Any:
        if isinstance(value, list):
            return [written(item) for item in value]
        if not isinstance(value, dict):
            return value
        if "$ref" in value:
            beside = {key: item for key, item in value.items() if key != "$ref"}
            return written(parts[value["$ref"].rpartition("/")[2]]) | beside
        return {key: written(item) for key, item in value.items()}

    flat: dict[str, Any] = written(schema)
    return flat


def _check(action: Action[Any, Any]) -> None:
    clear = {
        "name": NAME.fullmatch(action.name),
        "version": action.version >= 1,
        "summary": action.summary.strip(),
        # An action open to everybody would be a decision: none was taken.
        "required_scopes": action.required_scopes,
    }
    for field, value in clear.items():
        if not value:
            raise InvalidAction(f"{action.name}: {field} is missing or not possible")
    for field, possible in ENFORCED.items():
        if getattr(action, field) not in possible:
            raise InvalidAction(f"{action.name}: nothing enforces this {field} yet")
    if (action.risk != "read") != issubclass(action.input_model, Change):
        raise InvalidAction(f"{action.name}: a request_id goes with a change, and only with a change")
