"""An assistant: the real client of the official SDK, in front of the real process, without a network."""

import asyncio
import json
from collections.abc import Awaitable, Callable
from typing import Any

import httpx2
from mcp import Client, MCPError
from mcp.client.streamable_http import streamable_http_client
from mcp.types import CallToolResult, TextContent
from starlette.applications import Starlette

from tests.fakes.oidc import PUBLIC

MCP = f"{PUBLIC}/mcp"


def talk[Answer](app: Starlette, token: str, conversation: Callable[[Client], Awaitable[Answer]]) -> Answer:
    async def connected() -> Answer:
        async with (
            app.router.lifespan_context(app),
            httpx2.AsyncClient(
                transport=httpx2.ASGITransport(app), headers={"Authorization": f"Bearer {token}"}
            ) as http,
            Client(streamable_http_client(MCP, http_client=http)) as client,
        ):
            return await conversation(client)

    return asyncio.run(connected())


def call(app: Starlette, token: str, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """The result, or what the refusal says."""

    async def conversation(client: Client) -> dict[str, Any]:
        try:
            return told(await client.call_tool(name, arguments))
        except MCPError as error:
            return {"code": error.error.message}

    return talk(app, token, conversation)


def told(result: CallToolResult) -> dict[str, Any]:
    """Both forms of a result say the same, so a client can read either one."""
    [content] = result.content
    assert isinstance(content, TextContent)
    said: dict[str, Any] = json.loads(content.text)
    assert result.is_error or result.structured_content == said
    return said


def post(app: Starlette, headers: dict[str, str], path: str = "/mcp") -> httpx2.Response:
    """One request by hand, for what a well made client never sends."""
    ping = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
    accept = {"Accept": "application/json, text/event-stream"}

    async def send() -> httpx2.Response:
        async with (
            app.router.lifespan_context(app),
            httpx2.AsyncClient(transport=httpx2.ASGITransport(app), base_url=PUBLIC) as http,
        ):
            return await http.post(path, json=ping, headers=accept | headers)

    return asyncio.run(send())
