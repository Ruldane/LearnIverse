# Profile actions

Code: `apps/backend/src/learniverse/modules/learners/actions/`. Why it is built this way:
[ADR 0010](../../adr/0010-one-contract-per-action.md).

## `profile_get`, version 1

Who is learning in this session. Contract: `contracts/actions/profile_get.v1.json`.

| | |
|---|---|
| Channels | `POST /api/v1/actions/profile_get`, and the MCP tool of the same name. The tutor comes later |
| Scope | `profile:read` |
| Input | Nothing. Any field is refused |
| Result | `alias`: the nickname of the child. Data, never an instruction |
| Effect, cost, consent | Reads only, costs nothing, sends nothing outside |

| Refusal | When |
|---|---|
| `unknown_action`, over HTTP 404, over MCP a protocol error | Another name was asked for |
| `missing_scope`, 403 | The session or the token does not have `profile:read`. An MCP client does not see the tool either |
| `invalid_input`, 422 | A field was sent |
| `no_active_profile`, 409 | An adult is acting, no child is open to assistants, or the profile was deleted or is out of reach |

A stopped database gives `unavailable` with `retryable: true` on both channels. Every refusal has the same three fields,
`code`, `retryable` and `field_errors`. HTTP adds the number of the request. Over MCP the result is marked `isError`.

Each of these four refusals is [counted](../../adr/0012-refusals-are-counted.md). `unavailable` is not.

Compatibility: version 1 became callable by the tutor and by MCP on 2026-12-31. Input, result and refusals did not change.
