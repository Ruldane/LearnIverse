"""The actions that the tutor can call, as MCP tools. Each one is read in the catalog, never written here."""

import json
import logging
from collections.abc import Awaitable, Callable
from dataclasses import asdict
from typing import Any
from urllib.parse import urlsplit

from mcp import MCPError
from mcp.server import Server, ServerRequestContext
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import (
    INTERNAL_ERROR,
    INVALID_PARAMS,
    CallToolRequestParams,
    CallToolResult,
    ListToolsResult,
    PaginatedRequestParams,
    TextContent,
    Tool,
    ToolAnnotations,
)
from pydantic import AnyHttpUrl
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route
from starlette.types import ASGIApp, Receive, Scope, Send

from learniverse.actions.catalog import Action, Catalog
from learniverse.actions.dispatcher import ActionRefused, Caller, Dispatcher, FieldError, Receipts, Refusals
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import Unavailable
from learniverse.modules.identity.public import Refused

PATH = "/mcp"
type Recognise = Callable[[str], Awaitable[tuple[Actor | None, frozenset[str]]]]
type Context = ServerRequestContext[Any, Request]
log = logging.getLogger(__name__)


class Recognised(AccessToken):
    """The token, and who it is worth."""

    caller: Caller


class Tokens:
    def __init__(self, recognise: Recognise) -> None:
        self._recognise = recognise

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            actor, scopes = await self._recognise(token)
        except Refused as reason:
            log.warning("token refused: %s", reason)
            return None
        return Recognised(
            token=token, client_id="", scopes=sorted(scopes), caller=Caller(actor, scopes, "mcp")
        )


class SayUnavailable:
    """A stopped sign-in service or database is not a refusal: the client keeps its token and tries again."""

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        try:
            await self._app(scope, receive, send)
        except Unavailable as error:
            log.warning("unavailable: %s", error)
            body = _problem("unavailable", retryable=True)
            await JSONResponse(body, 503, {"Cache-Control": "no-store"})(scope, receive, send)


def create_server(
    catalog: Catalog,
    refusals: Refusals,
    receipts: Receipts,
    recognise: Recognise,
    is_ready: Callable[[], Awaitable[bool]],
    public_url: str,
    issuer: str,
) -> Starlette:
    # Others do not exist on this channel, even for somebody who knows their name.
    actions = {action.name: action for action in catalog if action.agent_callable}
    dispatcher = Dispatcher(Catalog(actions.values()), refusals, receipts)

    async def list_tools(context: Context, _: PaginatedRequestParams | None) -> ListToolsResult:
        tools = [_tool(action) for action in dispatcher.visible(_caller(context))]
        # It depends on the token: nobody between us and the client may give it to somebody else.
        return ListToolsResult(tools=tools, cache_scope="private", ttl_ms=0)

    async def call_tool(context: Context, asked: CallToolRequestParams) -> CallToolResult:
        return await _call(dispatcher, _caller(context), asked)

    async def ready(_: Request) -> Response:
        return Response(status_code=200 if await is_ready() else 503)

    resource = AnyHttpUrl(f"{public_url}{PATH}")
    app = Server("learniverse", on_list_tools=list_tools, on_call_tool=call_tool).streamable_http_app(
        streamable_http_path=PATH,
        json_response=True,
        stateless_http=True,
        transport_security=TransportSecuritySettings(
            allowed_hosts=[urlsplit(public_url).netloc], allowed_origins=[public_url]
        ),
        auth=AuthSettings(
            issuer_url=AnyHttpUrl(issuer),
            resource_server_url=resource,
            # Asked for when signing in. The dispatcher decides at each call.
            scopes_supported=sorted(
                {scope for action in actions.values() for scope in action.required_scopes}
            ),
            # The audience is checked with the signature, in `recognise`.
            validate_token_resource=False,
        ),
        token_verifier=Tokens(recognise),
        custom_starlette_routes=[Route("/health/ready", ready)],
    )
    app.add_middleware(SayUnavailable)
    return app


def _caller(context: Context) -> Caller:
    assert context.request is not None
    token: Recognised = context.request.user.access_token
    return token.caller


def _tool(action: Action[Any, Any]) -> Tool:
    said = action.contract()
    reads = action.risk == "read"
    return Tool(
        name=action.name,
        description=action.summary,
        input_schema=said["input_schema"],
        output_schema=said["output_schema"],
        annotations=ToolAnnotations(read_only_hint=reads, idempotent_hint=None if reads else True),
    )


async def _call(dispatcher: Dispatcher, caller: Caller, asked: CallToolRequestParams) -> CallToolResult:
    try:
        result = await dispatcher.invoke(caller, asked.name, asked.arguments or {})
    except ActionRefused as refused:
        if refused.code == "unknown_action":
            raise MCPError(INVALID_PARAMS, refused.code) from None
        return _said(_problem(refused.code, retryable=False, fields=refused.field_errors), refused=True)
    except Unavailable as error:
        log.warning("unavailable: %s", error)
        return _said(_problem("unavailable", retryable=True), refused=True)
    except Exception as error:
        # Its message could hold the work of a child.
        log.error("%s failed: %s", asked.name, type(error).__name__)
        raise MCPError(INTERNAL_ERROR, "internal_error") from None
    return _said(result.model_dump(mode="json"), refused=False)


def _problem(code: str, *, retryable: bool, fields: tuple[FieldError, ...] = ()) -> dict[str, Any]:
    return {"code": code, "retryable": retryable, "field_errors": [asdict(field) for field in fields]}


def _said(said: dict[str, Any], *, refused: bool) -> CallToolResult:
    text = TextContent(text=json.dumps(said, ensure_ascii=False))
    # A client checks a structured result against the schema of a success.
    return CallToolResult(content=[text], structured_content=None if refused else said, is_error=refused)
