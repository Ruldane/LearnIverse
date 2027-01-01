"""What an alert needs: a place that keeps it, and a way to the owner."""

from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.safeguarding.domain import Alert, RaisedAlert, Reason


class Alerts(Protocol):
    async def keep(self, actor: Actor, reason: Reason) -> None:
        """Raise `NoActiveProfile` when this is not the session of a child."""
        ...


class AlertBook(Protocol):
    async def read(self, actor: Actor) -> list[RaisedAlert] | None:
        """Those to read first. None for anybody else than the owner."""
        ...

    async def mark(self, actor: Actor, alert_id: UUID) -> bool:
        """False when there is no such alert for this person."""
        ...


class AlertDesk(Protocol):
    async def next(self) -> Alert | None:
        """One that did not leave yet, for this worker only until its next try."""
        ...

    async def left(self, alert_id: UUID) -> None: ...


class Postbox(Protocol):
    async def post(self, alert: Alert) -> None:
        """Raise `Unavailable` in any doubt: two e-mails are better than none."""
        ...
