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
| Result | `teachers`: for each one `id`, `name`, `about`, `opening`, `looking`, `chosen`. Before a choice, no one is `chosen` |
| `looking` | A way to look at the two strips of a [lesson](lesson.md). It helps: say it when `help` is `strips`, never before. See [ADR 0022](../../adr/0022-a-teacher-gives-a-tip-with-the-strips-only.md) |
| Effect, cost, consent | Reads only, costs nothing, sends nothing outside |

Refusals: the same four as [`profile_get`](profile.md), with `teacher:read` for `missing_scope`.

## `teacher_choose`, version 1

Change who helps the child of the session. Contract: `contracts/actions/teacher_choose.v1.json`. Why a repeat is safe:
[ADR 0017](../../adr/0017-one-request-one-effect.md).

| | |
|---|---|
| Channels | `POST /api/v1/actions/teacher_choose`, and the MCP tool of the same name |
| Scope | `teacher:write` |
| Input | `teacher`: an `id` of the list. `request_id`: a new random UUID for each wish, the same one only to send the same request again |
| Result | `teacher`: what this request chose. A later request can have chosen another one, `teacher_list` says who is chosen now |
| Effect, cost, consent | Replaces the choice of this child. Costs nothing, sends nothing outside |

Refusals: the same four as [`profile_get`](profile.md), with `teacher:write` for `missing_scope`, and `request_reused`, 409, when
the identifier already served for another teacher. After `unavailable`, send the same request again with the same
`request_id`.

## Add a teacher

Add the name in `domain.py`, the sentences in each file of `content/`, and a drawing in `features/teacher/ui/Drawing.tsx`. `opening`
must be true for every problem, `looking` for every pair of strips, without a number and without the answer. A missing sentence stops the process when it starts.
