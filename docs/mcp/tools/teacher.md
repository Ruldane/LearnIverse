# Teacher actions

Code: `apps/backend/src/learniverse/modules/teachers/actions/`. Why it is built this way:
[ADR 0015](../../adr/0015-a-child-chooses-a-written-teacher.md).

## `teacher_list`, version 1

Who can help a child to start, and who the child chose. Contract: `contracts/actions/teacher_list.v1.json`.

| | |
|---|---|
| Channels | `POST /api/v1/actions/teacher_list`, and the MCP tool of the same name. The tutor comes later |
| Scope | `teacher:read` |
| Input | `locale`: `en` or `fr`. Any other field is refused |
| Result | `teachers`: for each one `id`, `name`, `about`, `opening`, `chosen`. Before a choice, no one is `chosen` |
| Effect, cost, consent | Reads only, costs nothing, sends nothing outside |

Refusals: the same four as [`profile_get`](profile.md), with `teacher:read` for `missing_scope`.

Choosing is not a tool. The child does it on the page, with `PUT /api/v1/teacher`, see [identity](../../data/identity.md#profiles).

## Add a teacher

Add the name in `domain.py`, the sentences in each file of `content/`, and a drawing in `features/teacher/ui/Drawing.tsx`. The
sentence must be true for every problem. A missing sentence stops the process when it starts.
