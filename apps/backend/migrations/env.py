"""Alembic asks this file how to run. The connection and its transaction come from the caller."""

from alembic import context

context.configure(connection=context.config.attributes["connection"], version_table_schema="ops")
context.run_migrations()
