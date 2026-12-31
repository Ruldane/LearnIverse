"""The only way to an action, whatever the channel. A rule written anywhere else would not hold everywhere."""

import json
from collections.abc import Mapping
from dataclasses import dataclass

from pydantic import ValidationError

from learniverse.actions.catalog import Catalog, Contract
from learniverse.kernel.access import Actor


@dataclass(frozen=True)
class Caller:
    """Built by a channel from a verified session or token, never from the arguments of a call."""

    # None: a token that no child is open to. It never acts for the adult instead.
    actor: Actor | None
    scopes: frozenset[str]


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


class Dispatcher:
    def __init__(self, catalog: Catalog) -> None:
        self._catalog = catalog

    async def invoke(self, caller: Caller, name: str, raw: Mapping[str, object]) -> Contract:
        """Raise `ActionRefused`, or `Unavailable` when something does not answer."""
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
