# Identity data and sign-in

Why it is built this way: [ADR 0007](../adr/0007-sign-in-through-the-api.md). Fictional accounts only until risk R13 of
[risks](../architecture/risks.md) is closed.

## Sign in with a fictional account

Open the start page and choose "Sign in". Two accounts exist, `demo-parent` and `demo-teacher`, with one password made on
this computer. Copy it without showing it:

| System | Command |
|---|---|
| Windows | `Get-Content .secrets/identity_demo_password \| Set-Clipboard` |
| macOS | `pbcopy < .secrets/identity_demo_password` |
| Linux | `xclip -selection clipboard < .secrets/identity_demo_password` |

`DEMO_FIXTURES=false` in `.env` creates no account. It does not delete the ones that exist.

## What is kept

| Field | Purpose | Ends |
|---|---|---|
| `iam.users.issuer`, `subject` | Recognise the same person next time. Opaque identifier | With the account, deletion comes in T18 |
| `iam.users.status` | Refuse a disabled account | With the account |
| `iam.sessions.token_hash` | Recognise the cookie. SHA-256 only | Sign-out, or the first sign-in by anybody after its end |
| `iam.sessions.id_token` | Tell Keycloak which session to end. Holds the identifier, no name | Same |
| `iam.sessions.*_at` | End after 2 hours without use, 12 hours in any case | Same |
| `iam.workspaces.kind`, `created_at` | Know that it is a family space. No name is asked for | Deletion comes in T18 |
| `iam.workspaces.opened_by` | Open one family space per person. The API cannot read it | Emptied when the account is deleted |
| `iam.memberships.*` | Know who enters which space, with which role, since when, until when | With the account or the space |
| Database `identity` | User name and password hash, managed by Keycloak | With the account |

| Exit | What leaves |
|---|---|
| Browser | Two random cookies, out of reach of scripts. The ID token passes once in an address at sign-out |
| API log | The kind of a failure. No access log, because an address can hold a one-time code |
| Keycloak log | No sign-in event: a person can type a password in the field of the name |
| Outside this computer | Nothing |

Consequence: a failed sign-in leaves no trace. Ten failures in a row still block the account for a while.

Nothing about a space leaves this computer. The browser receives the identifier, kind and role of the person's own spaces.

`learniverse_app` can read and add users, not change or delete them. Disabling an account is done by the owner role today.

## Family spaces

| Request | Answer |
|---|---|
| `GET /api/v1/me` | The identifier of the person and their spaces: `id`, `kind`, `role` |
| `POST /api/v1/workspaces` | The family space of the person, opened now or before. 409 `family_left` if they were removed from it |

Nobody can be invited or removed from the page yet, see risk R3. The rules of the database are explained in
[database](database.md#add-a-table-that-belongs-to-a-workspace).

## Change a secret

Replace the content of the file in `.secrets/`, then:

| File | Then |
|---|---|
| `identity_client_secret` | `docker compose up --detach --wait --force-recreate identity api` |
| `identity_demo_password` | `docker compose up --detach --wait --force-recreate identity` |
| `identity_admin_password` | Used at the very first start only. Change the password in Keycloak first, then the file, or `identity` stays unhealthy |

`session_key` was made in T01-a and nothing reads it: sessions need no key.

## Open the administration

It is closed from outside on purpose. Use `kcadm.sh` inside the container `identity`, as `infra/identity/apply.sh` does.
