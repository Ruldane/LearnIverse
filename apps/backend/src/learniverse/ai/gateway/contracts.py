"""What is asked of a provider, and everything that can come back. See ADR 0037."""

from typing import Annotated, Literal, Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, JsonValue


class Exact(BaseModel):
    """Nothing more, nothing converted, nothing changed after."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


type Name = Annotated[str, Field(min_length=1, max_length=100)]
type Count = Annotated[int, Field(ge=0)]


class Material(Exact):
    """Something that was read somewhere. It is never an instruction, whatever it says."""

    handle: Annotated[str, Field(pattern=r"^[a-z]{2,8}_[0-9]{1,4}$")]
    text: Annotated[str, Field(min_length=1)]


class Order(Exact):
    """No place for a model, an address, a name or a child. Who asks does not choose them.

    Nor does it choose a provider: `only_for` is the one to whom a family agreed, and another sends nothing.
    """

    request_id: UUID
    purpose: Annotated[str, Field(pattern=r"^[a-z][a-z_]{0,39}$")]
    prompt: Annotated[str, Field(pattern=r"^[a-z][a-z-]{0,39}/[0-9]+\.[0-9]+\.[0-9]+$")]
    instructions: Annotated[str, Field(min_length=1)]
    material: Annotated[list[Material], Field(max_length=40)]
    answer_schema: dict[str, JsonValue]
    most_output_tokens: Annotated[int, Field(ge=1)]
    only_for: Name | None = None


class Usage(Exact):
    input_tokens: Count
    output_tokens: Count


class Ok(Exact):
    """The provider finished. Nobody has checked the shape of `text` yet."""

    state: Literal["ok"] = "ok"
    text: str
    usage: Usage


class Refused(Exact):
    """The provider will not answer this. Another provider is never asked instead."""

    state: Literal["refused"] = "refused"
    usage: Usage


class Incomplete(Exact):
    """It stopped before a whole answer, most often at the ceiling. What it wrote is not used."""

    state: Literal["incomplete"] = "incomplete"
    usage: Usage


class Unavailable(Exact):
    """Nothing was done and nothing is paid. The same order can be sent later.

    `not_allowed` and `not_accepted` last until somebody looks: the key, the account, its limit, or the order.
    """

    state: Literal["unavailable"] = "unavailable"
    reason: Literal[
        "busy", "gateway_down", "no_fixture", "not_accepted", "not_allowed", "provider_down", "too_many"
    ]


class Unknown(Exact):
    """It may have been received, and paid. Nothing sends it again by itself."""

    state: Literal["unknown"] = "unknown"


type Outcome = Annotated[Ok | Refused | Incomplete | Unavailable | Unknown, Field(discriminator="state")]


class Answer(Exact):
    request_id: UUID
    provider: Name
    model: Name
    outcome: Outcome


class OrderRefused(Exception):
    """A defect of who asks: nothing was sent, and sending it again would not help."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class Gateway(Protocol):
    async def ask(self, order: Order) -> Answer:
        """Once. Raise `OrderRefused`."""
        ...


class Provider(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def model(self) -> str: ...

    async def ask(self, order: Order) -> Outcome:
        """Once. Raise `OrderRefused` before anything is sent.

        Any other exception means that the order may have been received.
        """
        ...
