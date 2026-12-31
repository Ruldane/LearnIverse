# Database

Why it is built this way: [ADR 0006](../adr/0006-database-roles-and-migrations.md) for the roles,
[ADR 0008](../adr/0008-workspaces-refused-by-the-database.md) for the workspaces.

| Database | Owner | Holds |
|---|---|---|
| `learniverse` | `learniverse_owner` | The application |
| `identity` | `learniverse_identity` | The sign-in service. Its tables belong to Keycloak |

| Role | Used by | Can | Cannot |
|---|---|---|---|
| `postgres` | The operator, inside the container | Everything | Sign in from a service: none has its password |
| `learniverse_owner` | `migrate` | Change the structure | Open `identity`, bypass row security |
| `learniverse_app` | `api` | What a migration grants by name | Create, own or alter anything, open `identity` |
| `learniverse_identity` | `identity` | Everything in `identity` | Open `learniverse` |

| Table | Owner module | Readers | Retention |
|---|---|---|---|
| `ops.alembic_version` | operations | `api`, for `/health/ready` | One row, no personal data |
| `iam.users`, `iam.sessions`, `iam.workspaces`, `iam.memberships` | identity | `api` | See [identity](identity.md) |

## Add a migration

1. Add `apps/backend/migrations/versions/r0004_<what>.py` with `revision = "0004"` and `down_revision = "0003"`.
2. Create a schema when the first table needs it. Grant each right to `learniverse_app` by name: nothing is granted by default.
3. Keep the previous release working. Never edit a migration that was shared.
4. The step from each previous revision is tested on an empty schema. When a table holds rows, add a test with rows.
5. Run the integration tests, see [checks](../quality/checks.md#backend).

## Add a table that belongs to a workspace

Replace `notes` and its schema. The integration tests refuse a new table that forgets the key, the two `ALTER` or the policy.

```sql
CREATE TABLE learn.notes (
    workspace_id uuid NOT NULL REFERENCES iam.workspaces ON DELETE CASCADE,
    id uuid NOT NULL DEFAULT uuidv7(),
    body text NOT NULL,
    PRIMARY KEY (workspace_id, id)
);
ALTER TABLE learn.notes ENABLE ROW LEVEL SECURITY;
ALTER TABLE learn.notes FORCE ROW LEVEL SECURITY;
CREATE POLICY same_workspace ON learn.notes TO learniverse_app
    USING (workspace_id = (SELECT iam.allowed_workspace()));
GRANT SELECT, INSERT, UPDATE, DELETE ON learn.notes TO learniverse_app;
```

- A link to another table of the workspace uses both columns: `FOREIGN KEY (workspace_id, note_id)`. No test sees a
  link that forgets the first one.
- Keep the `SELECT` around the function: the right is then checked once per query, not once per row.
- Without `WITH CHECK`, the same condition applies to what is written.
- This wall separates families, not two children of one family. That condition arrives with profiles, T02-d.
- In the code, open the transaction with the person and the workspace: `adapters/postgres/transactions.py`. The person comes
  from the session. The workspace can come from a request, because PostgreSQL checks it.

A person who belongs to no workspace, or names a wrong one, sees zero rows and no error.

## Repair a role or change a password

Data is kept. Replace the content of the file in `.secrets/`, then:

```bash
docker compose up --detach --wait --force-recreate postgres
docker compose exec postgres psql --quiet --file /docker-entrypoint-initdb.d/roles.sql
docker compose up --detach --wait --force-recreate api
```

The first command makes the container read the new file. Between it and the last one, the API can report itself not ready.
A later ticket that adds a role to `roles.sql` applies it with the second command.

## Not covered yet

- Backup and restore: planned in T23. See risk R13 in [risks](../architecture/risks.md).
- Two profiles of one family: T02-d.
