# MCP scope

State: the process `mcp` offers thirteen tools, [`profile_get`](tools/profile.md),
[`first_activity_get`, `worksheet_get`, `lesson_start`, `lesson_get`, `hint_request`, `attempt_submit`, `explanation_submit`, `problem_get`, `problem_submit`, `today_get`](tools/lesson.md),
[`teacher_list` and `teacher_choose`](tools/teacher.md), to an adult's own client.
How to connect one: [connect](connect.md).
Source: blueprint card [s08b](../../references/blueprint/v1/s08b.md).

## Parity rule

Every action the tutor can call has an MCP tool with the same name, schema, rights, consent, budget, result and
refusal. A merge is blocked when an action marked `agent_callable` has no tool or no parity test.

A client sees only the tools whose rights its token has. The dispatcher checks the same rights again at each call, and
[counts each refusal](../adr/0012-refusals-are-counted.md) on both channels.

## Deliberately excluded from every channel

| Operation | Reason |
|---|---|
| Read a provider key or any secret | Held by the gateway and the operator only |
| Change one's own rights or scopes | Privilege escalation |
| Grant an approval on behalf of a human | An approval is a human act |
| Obtain a shell, a file system path or a database query | Not an educational action |
| Call development agents or repository tools | Different team, different trust boundary |
| Read or write what an adult says about how a child learns | It can sound like a label, and it leaves this computer with an application. [ADR 0013](../adr/0013-a-brief-is-closed-choices.md) |
| Open the door of a family to the web, or give an address | The choice of an adult, for the whole family. [ADR 0058](../adr/0058-the-door-of-a-family-is-closed-until-an-adult-opens-it.md) |
| Send, read or erase the documents of a child | They can show a solution or a remark of a teacher, and only adults read them. [ADR 0027](../adr/0027-documents-in-the-database.md) |
| Say that a child is in danger (`alert_raise`) | The child touches it on our page. An application of somebody else must not speak for them. [ADR 0049](../adr/0049-an-alert-is-never-given-up-and-the-family-does-not-see-it.md) |
| Ask a question in the words of a child (`POST /api/v1/question`, not an action) | It is read for danger and can tell the owner. A receipt would keep the answer, and an application of somebody else must not speak for a child. [ADR 0074](../adr/0074-what-a-child-writes-is-read-for-danger-first.md) |
| Say that something looks wrong in a lesson (`trouble_report`) | It is about what our page shows, and the child touches it there. An application of somebody else must not speak for them. [ADR 0067](../adr/0067-a-child-says-that-something-looks-wrong.md) |
| Read or change where a child works (`world_get`, `world_choose`) | Only our page draws a place. An assistant has nothing to show there, and would move a child who did not ask. [ADR 0064](../adr/0064-the-place-of-a-child-is-theirs-alone.md) |
| Read or change how a child sees or hears a lesson (`view_get`, `view_choose`) | It can say how a child sees, reads or understands. Only the page that obeys it needs it. [ADR 0066](../adr/0066-a-child-chooses-how-a-lesson-is-seen.md) |
| Read or mark the alerts of children | The owner only, on a page. An assistant acts for one child, never for the owner. [ADR 0050](../adr/0050-the-owner-is-named-on-the-computer.md) |
| Read the answer key of a worksheet | An assistant acts for a child, and the key is for an adult. [ADR 0026](../adr/0026-a-file-is-kept-for-its-document.md) |
| Follow a job (`job_get`, `job_cancel`) | Nobody can ask for a job yet. Both come with the first one. [ADR 0018](../adr/0018-the-history-of-a-job.md) |

An action that exists in the product and is not callable by the tutor is added here with its reason.

## Add an action

1. Declare it in `modules/<module>/actions/<name>.py` and add it to `bootstrap/catalog.py`.
2. If it needs a consent, a budget, an approval, a job or a trace of its successes, the process refuses to start: write that protection
   first, then widen `ENFORCED` in `actions/catalog.py`.
3. If it writes, its input is a `Change`: the dispatcher then makes each request once. It touches our database only, its answer
   holds no words of a child, and it never waits for a model. See [ADR 0017](../adr/0017-one-request-one-effect.md).
4. Run `backend-checks`. The failing test shows the contract to record in `contracts/actions/`. Once others use it, a
   change that breaks them needs a new version, and the old file stays.
5. Describe it in `tools/<family>.md`. The text under an input or a result class is public.
6. Give both channels the same questions in `tests/integration/test_parity.py`: one success, one refusal, one wrong input.
7. A new scope is added in `infra/identity/apply.sh`, `infra/identity/assistant.json` and `SESSION_SCOPES`. Decide first what
   may leave this computer: an assistant is an application that Learniverse does not control.
