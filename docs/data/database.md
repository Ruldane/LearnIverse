# Database

Why it is built this way: [ADR 0006](../adr/0006-database-roles-and-migrations.md).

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
| `iam.users`, `iam.sessions` | identity | `api` | See [identity](identity.md) |

## Add a migration

1. Add `apps/backend/migrations/versions/r0003_<what>.py` with `revision = "0003"` and `down_revision = "0002"`.
2. Create a schema when the first table needs it. Grant each right to `learniverse_app` by name: nothing is granted by default.
3. Keep the previous release working. Never edit a migration that was shared.
4. The step from each previous revision is tested on an empty schema. When a table holds rows, add a test with rows.
5. Run the integration tests, see [checks](../quality/checks.md#backend).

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
- Row level security: arrives with the first table that belongs to a workspace, T02-c.
