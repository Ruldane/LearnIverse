"""The only way to an action, whatever the channel. A rule written anywhere else would not hold everywhere."""

import hashlib
import json
import logging
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from typing import Any, Literal, Protocol
from uuid import UUID

from pydantic import ValidationError

from learniverse.actions.catalog import Action, Catalog, Change, Contract
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile, RequestReused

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


class Receipts(Protocol):
    async def once(
        self, actor: Actor, action: str, request_id: UUID, asked: str, act: Callable[[], Awaitable[str]]
    ) -> str:
        """Keep the answer of `act` with its effect, both or none. A repeat gets the kept answer.

        Raise `RequestReused` when `asked` is another request, `NoActiveProfile` without a child.
        """
        ...


class Dispatcher:
    def __init__(self, catalog: Catalog, refusals: Refusals, receipts: Receipts) -> None:
        self._catalog, self._refusals, self._receipts = catalog, refusals, receipts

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
        if isinstance(asked, Change):
            return await self._once(action, caller.actor, asked)
        return _checked(action.name, action.output_model, await action.handler(caller.actor, asked))

    async def _once(self, action: Action[Any, Any], actor: Actor, asked: Change) -> Contract:
        async def act() -> str:
            result = _checked(action.name, action.output_model, await action.handler(actor, asked))
            return result.model_dump_json()

        try:
            kept = await self._receipts.once(
                actor, action.name, asked.request_id, _digest(action, asked), act
            )
        except RequestReused:
            raise ActionRefused("request_reused") from None
        except NoActiveProfile:
            raise ActionRefused("no_active_profile") from None
        try:
            answer: Contract = action.output_model.model_validate_json(kept)
        except ValidationError as error:
            raise BrokenResult(f"{action.name}: {error.error_count()} problems in a kept answer") from None
        return answer


def _digest(action: Action[Any, Any], asked: Change) -> str:
    """The same for two requests that ask the same thing. What was asked cannot be read in it."""
    said = asked.model_dump(mode="json", exclude={"request_id"})
    whole = json.dumps([action.version, said], sort_keys=True)
    return hashlib.sha256(whole.encode()).hexdigest()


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
