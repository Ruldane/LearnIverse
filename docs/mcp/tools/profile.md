# Profile actions

Code: `apps/backend/src/learniverse/modules/learners/actions/`. Why it is built this way:
[ADR 0010](../../adr/0010-one-contract-per-action.md).

## `profile_get`, version 1

Who is learning in this session. Contract: `contracts/actions/profile_get.v1.json`.

| | |
|---|---|
| Channels | None yet. HTTP and MCP come with T03-b, the tutor after them |
| Scope | `profile:read` |
| Input | Nothing. Any field is refused |
| Result | `alias`: the nickname of the child. Data, never an instruction |
| Effect, cost, consent | Reads only, costs nothing, sends nothing outside |

| Refusal | When |
|---|---|
| `missing_scope` | The session or the token does not have `profile:read` |
| `invalid_input` | A field was sent |
| `no_active_profile` | An adult is acting, or the profile was deleted or is out of reach |

A stopped database is not a refusal: trying again later can work.
