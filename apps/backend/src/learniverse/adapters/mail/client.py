"""The end of the wire where the worker is. In doubt, the letter did not leave."""

import asyncio

import httpx2

from learniverse.adapters.mail.server import Notice
from learniverse.kernel.errors import Unavailable
from learniverse.modules.safeguarding.public import Alert

# Less than the minute after which the alert is taken again.
SECONDS = 50.0


class HttpPostbox:
    def __init__(self, origin: str, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        self._origin, self._transport = origin, transport

    async def post(self, alert: Alert) -> None:
        said = Notice(id=alert.id, raised_at=alert.raised_at, tries=alert.tries).model_dump_json()
        try:
            async with (
                asyncio.timeout(SECONDS),
                httpx2.AsyncClient(transport=self._transport, timeout=SECONDS, trust_env=False) as client,
            ):
                status = (await client.post(f"{self._origin}/alert", content=said)).status_code
        except (TimeoutError, httpx2.HTTPError) as error:
            raise Unavailable(f"mail: {type(error).__name__}") from None
        if status != 204:
            raise Unavailable(f"mail: {status}")


class NoPostbox:
    """Nobody gave a mail account. The alert waits, and the log says it at each try."""

    async def post(self, alert: Alert) -> None:
        raise Unavailable("no mail account, see docs/runbooks/alert-mail.md")
