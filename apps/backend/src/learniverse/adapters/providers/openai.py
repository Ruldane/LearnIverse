"""OpenAI, asked once. Its errors are read by their code before their number, see ADR 0040."""

import logging
import os
from collections.abc import Mapping
from copy import deepcopy

import httpx2
from openai import APIConnectionError, APIStatusError, AsyncOpenAI, DefaultAsyncHttpx2Client
from openai.lib._pydantic import _ensure_strict_json_schema
from openai.types.responses import Response

from learniverse.adapters.providers.material import said
from learniverse.ai.gateway.contracts import (
    Incomplete,
    Ok,
    Order,
    OrderRefused,
    Outcome,
    Refused,
    Unavailable,
    Usage,
)

log = logging.getLogger(__name__)

ADDRESS = "https://api.openai.com/v1"
# The gateway stops an order that is too long. Only the time to reach somebody is counted here.
PATIENCE = httpx2.Timeout(None, connect=5.0)
# The library takes them without asking: headers of its own, and who pays.
TAKEN = ("OPENAI_CUSTOM_HEADERS", "OPENAI_ORG_ID", "OPENAI_PROJECT_ID")

REFUSALS = {"invalid_prompt", "bio_policy", "misalignment_policy_violation"}
LIMITS = {
    "credit_balance_exhausted",
    "organization_spend_limit_exceeded",
    "project_spend_limit_exceeded",
    "api_key_spend_limit_exceeded",
    "organization_usage_limit_exceeded",
}
NOT_WRITTEN = {
    "oneOf",
    "allOf",
    "not",
    "if",
    "then",
    "else",
    "dependentRequired",
    "dependentSchemas",
    "patternProperties",
}


class OpenAIProvider:
    name = "openai"

    def __init__(self, key: str, model: str, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        for variable in TAKEN:
            if variable in os.environ:
                raise SystemExit(f"{variable} is set. Remove it: nothing chooses who pays, or adds a header.")
        logging.getLogger("openai").setLevel(logging.WARNING)
        self.model = model
        self._client = AsyncOpenAI(
            api_key=key,
            base_url=ADDRESS,
            timeout=PATIENCE,
            max_retries=0,
            http_client=DefaultAsyncHttpx2Client(
                transport=transport, follow_redirects=False, trust_env=False
            ),
        )

    async def ask(self, order: Order) -> Outcome:
        shape = _strict(order.answer_schema)
        try:
            return _outcome(
                await self._client.responses.create(
                    model=self.model,
                    instructions=order.instructions,
                    input=[{"role": "user", "content": said(order.material)}],
                    max_output_tokens=order.most_output_tokens,
                    store=False,
                    reasoning={"effort": "medium"},
                    text={
                        "format": {"type": "json_schema", "name": "answer", "strict": True, "schema": shape}
                    },
                )
            )
        except APIStatusError as error:
            # Never its message: it can repeat words of the order.
            log.warning("openai: %s %s %s, %s", error.status_code, error.type, error.code, error.request_id)
            return _not_done(error)
        except APIConnectionError as error:
            if isinstance(error.__cause__, httpx2.ConnectError | httpx2.ConnectTimeout):
                return Unavailable(reason="provider_down")
            raise


def _strict(shape: Mapping[str, object]) -> dict[str, object]:
    """Each field required and nothing more, as OpenAI asks. Who asked still checks with its own class."""
    try:
        # It changes what it receives.
        mine = deepcopy(dict(shape))
        strict = _ensure_strict_json_schema(mine, path=(), root=mine)
    except Exception:
        # Nothing is sent yet, and it fails in many ways.
        raise OrderRefused("shape_not_supported") from None
    if strict.get("type") != "object" or not _written(strict):
        raise OrderRefused("shape_not_supported")
    return strict


def _written(shape: object) -> bool:
    if not isinstance(shape, dict) or NOT_WRITTEN & shape.keys():
        return False
    if not {"type", "anyOf", "$ref", "enum", "const"} & shape.keys():
        return False
    if shape.get("additionalProperties", False) is not False:
        return False
    inside = [
        *shape.get("properties", {}).values(),
        *shape.get("$defs", {}).values(),
        *shape.get("anyOf", []),
    ]
    if shape.get("type") == "array":
        inside.append(shape.get("items"))
    return all(_written(one) for one in inside)


def _outcome(response: Response) -> Outcome:
    told = response.usage
    if told is None or response.status not in ("completed", "incomplete"):
        raise RuntimeError("not an end")
    usage = Usage(input_tokens=told.input_tokens, output_tokens=told.output_tokens)
    parts = [part for item in response.output if item.type == "message" for part in item.content]
    why = response.incomplete_details.reason if response.incomplete_details else None
    if why == "content_filter" or any(part.type == "refusal" for part in parts):
        return Refused(usage=usage)
    texts = [part.text for part in parts if part.type == "output_text"]
    if response.status == "completed" and texts:
        return Ok(text=texts[-1], usage=usage)
    return Incomplete(usage=usage)


def _not_done(error: APIStatusError) -> Outcome:
    """Said before a model ran. Anything else may have been paid, and is raised again."""
    if error.status_code in (400, 403) and error.code in REFUSALS:
        return Refused(usage=Usage(input_tokens=0, output_tokens=0))
    if error.status_code == 429 and (error.code in LIMITS or error.type == "insufficient_quota"):
        return Unavailable(reason="not_allowed")
    if error.status_code == 429 or (error.status_code == 503 and error.code == "server_is_overloaded"):
        return Unavailable(reason="busy")
    if error.status_code in (401, 403, 404):
        return Unavailable(reason="not_allowed")
    if error.status_code in (400, 422):
        return Unavailable(reason="not_accepted")
    raise error
