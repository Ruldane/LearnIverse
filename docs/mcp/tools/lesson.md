# Lesson actions

Code: `apps/backend/src/learniverse/modules/lessons/actions/`. Why it is built this way:
[ADR 0014](../../adr/0014-the-server-applies-a-brief-without-showing-it.md) for the first problem,
[ADR 0019](../../adr/0019-the-place-in-a-lesson-is-computed.md) for the lesson,
[ADR 0020](../../adr/0020-help-that-was-asked-is-kept-with-the-lesson.md) for the help,
[ADR 0021](../../adr/0021-what-a-child-says-is-kept-as-their-word.md) for what the child says.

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

## `worksheet_get`, version 1

The worksheet that the child does on paper. Contract: `contracts/actions/worksheet_get.v1.json`.

| | |
|---|---|
| Channels | `POST /api/v1/actions/worksheet_get`, and the MCP tool of the same name |
| Scope | `lesson:read` |
| Input | `locale`: `en` or `fr` |
| Result | `title`, `goal`, `exercises` with their `number`, the two numbers of parts and the `statement`, and `page`: the address where a person who is signed in prints it or downloads the PDF |
| Effect, cost, consent | Reads only, costs nothing, sends nothing outside |

No solution, and no way to the answer key: [ADR 0026](../../adr/0026-a-file-is-kept-for-its-document.md).
Refusals: the same four as [`profile_get`](profile.md), with `lesson:read` for `missing_scope`.

## `lesson_start`, `lesson_get`, `hint_request`, `attempt_submit` and `explanation_submit`, version 1

A lesson where the child compares one part of two equal wholes. Code: `modules/tutoring/actions/`. Contracts: the file of each
name in `contracts/actions/`.

| | |
|---|---|
| Channels | `POST /api/v1/actions/<name>`, and the MCP tools of the same names. The [lesson page](../../design/lesson.md) uses them |
| Scope | `practice:use` |
| `lesson_start` | `lesson`: `unit_fractions`. `locale`. `request_id`. Starts a lesson, or gives the one that is open |
| `lesson_get` | `locale`. Gives `session`: the lesson that is open or the last one, null before the first, or when the last one was ended by another release |
| `attempt_submit` | `session_id` and `turn` as given with the question, `answer`: `first`, `second` or `unsure`, `locale`, `request_id` |
| `hint_request` | `session_id`, `turn`, `locale`, `request_id`. Shows the strips for the question that waits. The number stays the same |
| `explanation_submit` | `session_id`, `turn`, `explanation`: `bigger_number`, `guess`, `slip` or `other`, `locale`, `request_id`. What the child said, never your own idea |
| Effect, cost, consent | All but `lesson_get` keep something: a lesson, a request for help, an answer, what the child said. Costs nothing, sends nothing outside |

`lesson_start` chooses strips or pizzas for the first question ([ADR 0052](../../adr/0052-the-start-of-a-lesson-is-chosen-once.md)). The caller cannot choose, and is
not told why.

All five describe the lesson with the same words:

| Field | Meaning |
|---|---|
| `turn` | Number of the answer that is expected |
| `state` | `asking`, `done` (found without help), `to_see_again` (the lesson ended before that) |
| `last` | `independent_correct`, `assisted_correct`, `incorrect`, or `not_observed` when the child did not know |
| `question` | `scene` (`strips` or `pizzas`), the number of equal parts of the `first` and the `second`, the `statement`, `help` and `help_asked`. Null at the end |
| `presentation` | Null for the lesson that comes with the application. For one that a model wrote and an adult accepted: `by_ai`, `language`, `objective`, `explanations` and a solved `example`. Tell them before the first question, word for word. With `by_ai`, also say once that an AI wrote them |
| `again_on` | Null before the end. Then the day from which doing it again shows whether it stays. Earlier is allowed: never refuse it |
| `explanation` | `none`. `waiting`: after this wrong answer, ask the child how they chose, once. They may say nothing. Then what they said |

With `help` at `strips`, show two strips of the same length, cut into these parts, one above the other. No field says which answer
is right. `help_asked` is true when the child asked before answering: do not tell them that they were wrong. Ask for help only when
they ask for it.

Refusals: the same four as [`profile_get`](profile.md), with `practice:use` for `missing_scope`. `request_reused`, 409.
`question_changed`, 409: this lesson does not wait for this answer or this request, read `lesson_get`. It is also the answer for the lesson of
somebody else, and for one that an adult took back. `lesson_start` then gives another one.

## Add a language

Add `content/<language>.json` in the module, with the same names, then the language in `kernel/language.py`. A test compares the numbers
of each problem between languages. The contract gets a new value: record it.
