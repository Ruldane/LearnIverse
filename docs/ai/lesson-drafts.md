# Lessons that a model writes

State: a job asks the invented provider for a lesson and keeps it, and an adult decides about it on [a page](../design/lessons.md): [T12](../tickets/T12/README.md).
Decisions: [ADR 0043](../adr/0043-a-model-proposes-words-and-pairs-of-numbers.md), [ADR 0046](../adr/0046-a-draft-belongs-to-adults-until-one-accepts-it.md) and
[ADR 0047](../adr/0047-an-adult-accepts-and-can-take-it-back.md).
Code: `modules/lessons/application/drafts.py` checks, `ai/writer/drafting.py` is the job, `modules/lessons/adapters/drafts.py` keeps.

## Who decides what

| Part of a lesson | Model | Code | Person |
|---|---|---|---|
| Objective and explanations | Writes them | Refuses what is not plain words | Says if they are true |
| Evidence of an explanation | Names a handle | Checks that we gave it | Says if the passage says it |
| Numbers of the questions and of the example | Chooses pairs | From 2 to 12, never equal, never twice | |
| Side of the right answer | Has no place for it | As in the written lesson, so that guessing fails | |
| Sentence of a question, solution of the example | Has no place for them | Takes the written ones | |
| Right answer | Has no place for it | Computes it | |

## Refusals

`checked(draft, given)` gives a `Lesson`, or raises `BadDraft` with everything that is wrong, such as `explanations.0: link`.

| Code | What it means |
|---|---|
| `sign` | A digit, markup, a picture, or a sign that hides or breaks a line |
| `link` | Something that looks like an address |
| `no_letter` | Nothing to read |
| `unknown_evidence` | A handle that we did not give: it was invented |
| `page_alone` | The explanation rests on a page from school only. A fact has to carry the idea |
| `answer_shown` | Both numbers of a question are named in the same explanation, or across several |
| `same_numbers`, `pair_used_twice` | Not a question, or one that was already answered |

What has the wrong shape (a field too many, six questions, a number of 13) is refused before, by `asking`: see [gateway](gateway.md).

## Keep a draft

`PostgresDrafts.ask(adult, child, language)` gives the last draft of the child, or adds one and its job `write_lesson` when there is none or when the last
one failed or was refused. `last` only reads. Both give nothing to a child and to another family.

1. The two choices of the adult, pace and first help, and the [pages](pages-in-a-lesson.md) to which an adult agrees are fixed at once. A later choice is
   for the next one. A yes that ends stops this one.
2. The worker takes the job in a loop of its own, and sends each order through its [receipt](budgets.md).
3. The lesson is written once, in the transaction that ends the job. Its explanations then name their source, such as `fact:more-parts` or `page:` and the number of a yes.

| `failure` | Why | What helps |
|---|---|---|
| `unavailable` | The gateway or the provider did not answer three times, in about half a minute | `docker compose ps gateway`, then [providers](providers.md) |
| `needs_evidence`, `not_usable`, `refused`, `incomplete`, `unknown` | See [the writer](prompts/writer.md#what-comes-back) | Ask again. It is paid again |
| `family_budget_spent`, `budget_spent` | A [ceiling](budgets.md#the-two-ceilings) is reached | Wait, or raise it |
| `page_taken_back` | The yes for a page ended before the lesson was kept | Ask again: it is asked without that page |
| `another_recipient` | The `api` and the gateway name two different providers | Start both with the same files |
| `draft_gone` | The child was erased in the meantime | |
| `access_ended`, `worker_lost`, `broken`, `order_changed` | See [the jobs](../data/database.md#read-the-jobs) and [the receipts](budgets.md) | |

## Read a draft and decide

For an adult of the family, under `/api/v1/workspaces/{workspace_id}/profiles/{profile_id}/lesson-draft`. Code: `transports/http/lesson_drafts.py`.

| Route | What it does | Refusals |
|---|---|---|
| `GET` | The last draft, with its `state` and its `failure` | `no_draft`, 404 |
| `POST` `{"language"}` | Asks for one, or gives the one that is there | |
| `PUT` `/{draft_id}/decision` `{"decision"}` | `accepted` or `refused`, about this draft | `draft_changed`, 409: not written yet, refused before, or not of this child |

A child gets `adult_only`, 403, and somebody of another family `no_such_profile`, 404. `invented` is true when no model wrote the lesson.
The adult reads the right answer of each question, and under each explanation the passages on which it
rests: `rests_on` for our facts, `pages` for pages from school. The `pages` of the draft says how many were given.

| From | `accepted` | `refused` |
|---|---|---|
| Written, no decision | The next lesson that the child starts | Never shown |
| Accepted | Nothing changes | Taken back: it stops at once, even in the middle, and the answers stay |
| Refused | 409: ask for another one | Nothing changes |

The child does it with the same [actions](../mcp/tools/lesson.md) as the written lesson. A rule of PostgreSQL shows a child their accepted lesson only.

## Known limits

- The text keeps the language that was asked, and the question follows the page. A child can read one in French and the other in English.

- Checked does not mean true. "The more parts, the longer each one" passes.
- Words of numbers are known in French and in English only. Another language needs its words in `WORDS` first.
- `answer_shown` also refuses sentences that only describe the drawing. It is the price of a check that code can do.
- A lesson from a draft can use a pair of the [worksheet](../design/worksheet.md), so the child can meet it twice. The worksheet and its PDF are always ours: a model writes nothing on paper.
