# Lesson actions

Code: `apps/backend/src/learniverse/modules/lessons/actions/`. Why it is built this way:
[ADR 0014](../../adr/0014-the-server-applies-a-brief-without-showing-it.md) for the first problem,
[ADR 0019](../../adr/0019-the-place-in-a-lesson-is-computed.md) for the lesson,
[ADR 0020](../../adr/0020-help-that-was-asked-is-kept-with-the-lesson.md) for the help,
[ADR 0021](../../adr/0021-what-a-child-says-is-kept-as-their-word.md) for what the child says,
[ADR 0054](../../adr/0054-a-problem-is-a-few-questions-that-code-judges.md) for the problem that is answered,
[ADR 0055](../../adr/0055-what-is-used-today-is-read-by-both.md) for what is used today.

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
The words and the address are those of the sheet of the mat, even for a child who works elsewhere: the assistant does not know
where they work, and the page has a link to the sheet of each place. See [ADR 0065](../../adr/0065-a-place-has-its-own-page-on-paper.md).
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
| `found` | Questions found since the start of this lesson, with help or without. Say it if it pleases the child, never what is missing |
| `explanation` | `none`. `waiting`: after this wrong answer, ask the child how they chose, once. They may say nothing. Then what they said |

With `help` at `strips`, show two strips of the same length, cut into these parts, one above the other. No field says which answer
is right. `help_asked` is true when the child asked before answering: do not tell them that they were wrong. Ask for help only when
they ask for it.

Refusals: the same four as [`profile_get`](profile.md), with `practice:use` for `missing_scope`. `request_reused`, 409.
`question_changed`, 409: this lesson does not wait for this answer or this request, read `lesson_get`. It is also the answer for the lesson of
somebody else, and for one that an adult took back. `lesson_start` then gives another one.

## `problem_get` and `problem_submit`, version 1

The first maths problem, answered one question at a time. Code: `modules/tutoring/actions/`. Contracts: the file of each name in `contracts/actions/`.

| | |
|---|---|
| Channels | `POST /api/v1/actions/<name>`, and the MCP tools of the same names. The [start page](../../design/start-page.md) uses them |
| Scope | `practice:use` |
| `problem_get` | `locale`, and `again`: `true` when the child wants to do it again. It counts only after the end, and nothing is kept before an answer |
| `problem_submit` | `problem`, `run` and `turn` as given with the question, `answer`: a whole number, the `id` of a choice, or `unsure`. `locale`, `request_id` |
| Effect, cost, consent | `problem_submit` keeps an answer. Costs nothing, sends nothing outside |

Before the first question, tell the child that the adults of the family can read the answers.
Both give the same words: `state` and `last` as for a lesson, and `question`.

| Field | Meaning |
|---|---|
| `statement`, `ask` | The story, then what to find in it. Word for word |
| `choices` | Empty when the answer is a whole number. Otherwise the texts to show, in this order |
| `smaller` | `true`: one part of the question before, after a difficulty. Then that question comes back |
| `help`, `drawing` | When the question comes back. `drawing` is a fair share after one round: some plates with one biscuit each, and some beside |
| `solution` | With `to_see_again` only. No field gives the right answer before |

When it is `done`, ask the child to tell how they did it. Do not correct their words: a right number can be found in several ways.

Refusals: as for a lesson. `invalid_input`, 422: a word for a number, or a number for a choice. It is not a mistake of the child, ask again.
`question_changed`, 409: read `problem_get`. It also comes when an adult changed where a lesson starts, because the problem is then another one.

## `today_get`, version 1

What the next lesson of the child starts with. Code: `modules/tutoring/actions/`. Contract: `contracts/actions/today_get.v1.json`.

| | |
|---|---|
| Channels | `POST /api/v1/actions/today_get`, and the MCP tool of the same name. The [start page](../../design/start-page.md) uses it |
| Scope | `practice:use` |
| Input | Nothing. The session says which child |
| `lesson` | `strips`, `pizzas`, or `accepted`: a lesson that somebody of the family read and kept for them |
| `waiting` | `true`: a lesson is open, and it goes on first |
| `again_on` | The day from which doing it again shows whether it stays. Null before the first finished lesson |
| Effect, cost, consent | Reads only, costs nothing, sends nothing outside |

It never says why. When the child asks, send them to the adults of their family.
Refusals: the same four as [`profile_get`](profile.md), with `practice:use` for `missing_scope`.

## Add a language

Add `content/<language>.json` and `content/problems.<language>.json` in the module, with the same names, then the language in `kernel/language.py`. A test compares the numbers
of each problem between languages. The contract gets a new value: record it.
