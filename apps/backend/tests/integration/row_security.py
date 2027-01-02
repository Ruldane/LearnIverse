"""Which tables of a base would show the rows of one family or child to another? Used by the tests."""

from collections.abc import Sequence

from sqlalchemy import Connection, text

# Read before anybody is known, without any personal data, or out of reach of the application.
NOT_IN_A_WORKSPACE = [
    "ops.alembic_version",
    "iam.users",
    "iam.sessions",
    "ops.refusals",
    "iam.owner",
    "sources.looks",
]
# Who belongs where, and the child that an adult opened to assistants. Their rules are their own.
# Jobs and their events: a worker finds them before it knows whose they are, through functions only.
# Files hold a document written by us, the same for everybody. A kept key is hidden from a child.
# Calls to a model: what was spent outlives the family, so its key has no family. Through functions only.
# Alerts: the danger can be in the family, so nobody there reads or erases one. Through functions only.
# The tests attack them all directly.
OWN_RULES = [
    "ops.alerts",
    "iam.workspaces",
    "iam.memberships",
    "iam.assistants",
    "ops.jobs",
    "ops.job_events",
    "ops.model_calls",
    "ops.model_steps",
    "exports.files",
]
# Tables that every child of a family may read. Adding one here is a decision: write its reason next to it.
SHARED_IN_A_FAMILY: list[str] = []
# One rule looks across families on purpose, and only from inside a function: the owner of the application
# reads the nickname of a child who asked for help. For another role, it counts as a hole.
INSIDE_A_FUNCTION = ["learn.profiles.asked_for_help"]

UNPROTECTED = text("""
    WITH relation AS (
        SELECT c.oid, n.nspname || '.' || c.relname AS name,
               c.relrowsecurity AND c.relforcerowsecurity AS forced
        FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE c.relkind IN ('r', 'p', 'v', 'm', 'f')
          AND n.nspname NOT LIKE 'pg\\_%' AND n.nspname <> 'information_schema'
    ), condition AS (
        -- An empty USING or WITH CHECK means that the other one applies, or that there is nothing to check.
        SELECT p.polrelid AS oid, expression
        FROM pg_policy p, LATERAL (VALUES
            (pg_get_expr(p.polqual, p.polrelid)), (pg_get_expr(p.polwithcheck, p.polrelid))
        ) AS part (expression)
        WHERE p.polpermissive AND expression IS NOT NULL
          AND NOT (p.polrelid::regclass || '.' || p.polname = ANY (:inside_a_function)
                   AND p.polroles = ARRAY['learniverse_owner'::regrole::oid])
    )
    SELECT name FROM relation
    WHERE name <> ALL (:not_in_a_workspace)
      AND NOT (forced AND (name = ANY (:own_rules) OR (
        (SELECT a.attname FROM pg_index i
         JOIN pg_attribute a ON a.attrelid = i.indrelid AND a.attnum = i.indkey[0]
         WHERE i.indrelid = relation.oid AND i.indisprimary) IS NOT DISTINCT FROM 'workspace_id'
        AND EXISTS (SELECT FROM condition WHERE condition.oid = relation.oid)
        AND NOT EXISTS (
            SELECT FROM condition WHERE condition.oid = relation.oid AND (
                expression NOT LIKE '%allowed_workspace%'
                OR (expression NOT LIKE '%acting_profile%' AND name <> ALL (:shared))))
      )))
    ORDER BY name
""")


def unprotected(connection: Connection, shared: Sequence[str] = ()) -> list[str]:
    names = {
        "not_in_a_workspace": NOT_IN_A_WORKSPACE,
        "own_rules": OWN_RULES,
        "inside_a_function": INSIDE_A_FUNCTION,
        "shared": [*SHARED_IN_A_FAMILY, *shared],
    }
    return list(connection.execute(UNPROTECTED, names).scalars())
