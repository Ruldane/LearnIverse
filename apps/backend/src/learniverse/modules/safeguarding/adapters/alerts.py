"""Alerts in PostgreSQL, behind functions: a child adds, the worker sends, the owner reads."""

from uuid import UUID

from sqlalchemy import text

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.safeguarding.adapters.transactions import Begin
from learniverse.modules.safeguarding.domain import Alert, RaisedAlert, Reason

# No row for an adult, or for a profile that is out of reach.
RAISE = text("SELECT ops.raise_alert(:reason) FROM learn.profiles WHERE id = iam.acting_profile()")
NEXT = text("SELECT id, raised_at, tries FROM ops.next_alert()")
LEFT = text("SELECT ops.alert_left(:id)")
IS_OWNER = text("SELECT iam.is_owner()")
READ = text("SELECT id, raised_at, reason, alias, account, sent_at, read_at FROM ops.read_alerts()")
MARK = text("SELECT ops.mark_alert(:id)")


class PostgresAlerts:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def keep(self, actor: Actor, reason: Reason) -> None:
        async with self._begin(actor) as connection:
            if (await connection.execute(RAISE, {"reason": reason})).one_or_none() is None:
                raise NoActiveProfile


class PostgresAlertBook:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def read(self, actor: Actor) -> list[RaisedAlert] | None:
        async with self._begin(actor) as connection:
            if not (await connection.execute(IS_OWNER)).scalar_one():
                return None
            return [RaisedAlert(**row._mapping) for row in await connection.execute(READ)]

    async def mark(self, actor: Actor, alert_id: UUID) -> bool:
        async with self._begin(actor) as connection:
            marked: bool = (await connection.execute(MARK, {"id": alert_id})).scalar_one()
        return marked


class PostgresAlertDesk:
    def __init__(self, begin: Begin) -> None:
        self._begin = begin

    async def next(self) -> Alert | None:
        async with self._begin() as connection:
            row = (await connection.execute(NEXT)).one_or_none()
        return Alert(row.id, row.raised_at, row.tries) if row else None

    async def left(self, alert_id: UUID) -> None:
        async with self._begin() as connection:
            await connection.execute(LEFT, {"id": alert_id})
