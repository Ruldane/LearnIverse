"""Say which account is the owner of the application. By hand, see docs/runbooks/alert-mail.md."""

import os
import sys
from uuid import UUID

from sqlalchemy import Engine, text

from learniverse.adapters.postgres.connection import database_url, one_shot_engine

NAME = text("""
    INSERT INTO iam.owner (user_id) SELECT id FROM iam.users WHERE id = :account AND status = 'active'
    ON CONFLICT (only_one) DO UPDATE SET user_id = excluded.user_id, named_at = now() RETURNING user_id
""")


def name_owner(engine: Engine, account: UUID) -> bool:
    """It replaces the one before. False when nobody can sign in with this account."""
    with engine.begin() as connection:
        return connection.execute(NAME, {"account": account}).one_or_none() is not None


if __name__ == "__main__":
    try:
        [said] = sys.argv[1:]
        account = UUID(said)
    except ValueError:
        raise SystemExit("Give one account: the page /alerts shows yours.") from None
    if not name_owner(one_shot_engine(database_url(os.environ)), account):
        raise SystemExit("Nobody signed in with this account. Nothing changed.")
    print("Done. This account reads the alerts, and no other one.")
