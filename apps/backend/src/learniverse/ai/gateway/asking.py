"""For who asks: the shape of the answer is a class, sent as a schema and checked with the same class."""

import json
from collections.abc import Mapping
from dataclasses import dataclass

from pydantic import BaseModel, JsonValue, ValidationError

from learniverse.ai.gateway.contracts import (
    Gateway,
    Incomplete,
    Ok,
    Order,
    Refused,
    Unavailable,
    Unknown,
    Usage,
)


@dataclass(frozen=True)
class Ready[T: BaseModel]:
    value: T
    usage: Usage
    model: str


@dataclass(frozen=True)
class Misshapen:
    """`wrong` says where and what kind, for one repair. It never repeats what the model wrote."""

    wrong: list[str]
    usage: Usage


type Told[T: BaseModel] = Ready[T] | Misshapen | Refused | Incomplete | Unavailable | Unknown


async def asking[T: BaseModel](gateway: Gateway, order: Order, kind: type[T]) -> Told[T]:
    """Raise `OrderRefused`. The schema of the order is replaced by the one of `kind`."""
    schema = kind.model_json_schema()
    answer = await gateway.ask(order.model_copy(update={"answer_schema": schema}))
    if answer.request_id != order.request_id:
        return Unknown()
    if not isinstance(answer.outcome, Ok):
        return answer.outcome
    try:
        return Ready(kind.model_validate_json(answer.outcome.text), answer.outcome.usage, answer.model)
    except ValidationError as error:
        return Misshapen(_wrong(error, schema), answer.outcome.usage)


def _wrong(error: ValidationError, schema: Mapping[str, JsonValue]) -> list[str]:
    known = json.dumps(schema)

    def place(part: int | str) -> str:
        """A name that is not in the schema was invented by the model."""
        return str(part) if isinstance(part, int) or json.dumps(part) in known else "?"

    return [".".join(map(place, one["loc"])) + f": {one['type']}" for one in error.errors()]
