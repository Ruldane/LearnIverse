"""The only way to an action, whatever the channel. A rule written anywhere else would not hold everywhere."""

import json
import logging
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal, Protocol

from pydantic import ValidationError

from learniverse.actions.catalog import Action, Catalog, Contract
from learniverse.kernel.access import Actor

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Caller:
    """Built by a channel from a verified session or token, never from the arguments of a call."""

    # None: a token that no child is open to. It never acts for the adult instead.
    actor: Actor | None
    scopes: frozenset[str]
    channel: Literal["http", "mcp"]


@dataclass(frozen=True)
class FieldError:
    """`field` is empty when the contract does not know it: a refusal never repeats what was sent."""

    field: str
    problem: str


class ActionRefused(Exception):
    """The same code on every channel. Trying again without a change gives the same refusal."""

    def __init__(self, code: str, field_errors: tuple[FieldError, ...] = ()) -> None:
        super().__init__(code)
        self.code = code
        self.field_errors = field_errors


class BrokenResult(Exception):
    """A defect of an action. Its result stays here."""


class Refusals(Protocol):
    async def record(self, actor: Actor | None, channel: str, action: str | None, code: str) -> None:
        """Leave a trace. `action` is None when the catalog does not know the name: it could say anything."""
        ...


class Dispatcher:
    def __init__(self, catalog: Catalog, refusals: Refusals) -> None:
        self._catalog, self._refusals = catalog, refusals

    def visible(self, caller: Caller) -> list[Action[Any, Any]]:
        """What this caller has the right to ask for. Hiding protects nothing: `invoke` checks again."""
        return [action for action in self._catalog if action.required_scopes <= caller.scopes]

    async def invoke(self, caller: Caller, name: str, raw: Mapping[str, object]) -> Contract:
        """Raise `ActionRefused`, or `Unavailable` when something does not answer."""
        try:
            return await self._invoke(caller, name, raw)
        except ActionRefused as refused:
            await self._leave_a_trace(caller, name if self._catalog.find(name) else None, refused.code)
            raise

    async def _leave_a_trace(self, caller: Caller, action: str | None, code: str) -> None:
        try:
            await self._refusals.record(caller.actor, caller.channel, action, code)
        except Exception as error:
            # The answer does not depend on the trace. What is lost there is said here.
            log.warning("refusal not recorded: %s %s %s", caller.channel, code, type(error).__name__)

    async def _invoke(self, caller: Caller, name: str, raw: Mapping[str, object]) -> Contract:
        action = self._catalog.find(name)
        if action is None:
            raise ActionRefused("unknown_action")
        if not action.required_scopes <= caller.scopes:
            raise ActionRefused("missing_scope")
        asked = _read(action.input_model, raw)
        if caller.actor is None:
            raise ActionRefused("no_active_profile")
        return _checked(action.name, action.output_model, await action.handler(caller.actor, asked))


def _read(model: type[Contract], raw: Mapping[str, object]) -> Contract:
    """Through JSON, so that an identifier or a date is read the same way on every channel."""
    try:
        return model.model_validate_json(json.dumps(raw, allow_nan=False))
    except ValidationError as error:
        raise ActionRefused("invalid_input", _explain(model, error)) from None
    except (TypeError, ValueError):
        raise ActionRefused("invalid_input") from None


def _explain(model: type[Contract], error: ValidationError) -> tuple[FieldError, ...]:
    problems = error.errors(include_url=False, include_context=False, include_input=False)
    first = [(problem["loc"][0] if problem["loc"] else "", problem["type"]) for problem in problems]
    return tuple(FieldError(str(name) if name in model.model_fields else "", kind) for name, kind in first)


def _checked(name: str, model: type[Contract], result: object) -> Contract:
    if not isinstance(result, model):
        raise BrokenResult(f"{name}: another type")
    try:
        return model.model_validate(result)
    except ValidationError as error:
        raise BrokenResult(f"{name}: {error.error_count()} problems") from None
