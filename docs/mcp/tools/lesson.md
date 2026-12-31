# Lesson actions

Code: `apps/backend/src/learniverse/modules/lessons/actions/`. Why it is built this way:
[ADR 0014](../../adr/0014-the-server-applies-a-brief-without-showing-it.md).

## `first_activity_get`, version 1

The first maths problem of the child who is learning. Contract: `contracts/actions/first_activity_get.v1.json`.

| | |
|---|---|
| Channels | `POST /api/v1/actions/first_activity_get`, and the MCP tool of the same name. The tutor comes later |
| Scope | `lesson:read` |
| Input | `locale`: `en` or `fr`. Any other field is refused |
| Result | `statement`: the problem, to give to the child word for word. No solution, and no reason for the choice |
| Effect, cost, consent | Reads only, costs nothing, sends nothing outside |

The server chooses from what an adult said for maths. The caller cannot choose, and is not told.
Refusals: the same four as [`profile_get`](profile.md), with `lesson:read` for `missing_scope`.

## Add a language

Add `content/<language>.json` in the module, with the same names, then the language in `domain.py`. A test compares the numbers
of each problem between languages. The contract gets a new value: record it.
