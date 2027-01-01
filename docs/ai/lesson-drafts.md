# Lessons that a model writes

State: a job asks the invented provider for a lesson and keeps it. No page and no route asks for one yet: [T12](../tickets/T12/README.md).
Decisions: [ADR 0043](../adr/0043-a-model-proposes-words-and-pairs-of-numbers.md) and [ADR 0046](../adr/0046-a-draft-belongs-to-adults-until-one-accepts-it.md).
Code: `modules/lessons/application/drafts.py` checks, `ai/writer/drafting.py` is the job, `modules/lessons/adapters/drafts.py` keeps.

## Who decides what

| Part of a lesson | Model | Code | Person |
|---|---|---|---|
| Objective and explanations | Writes them | Refuses what is not plain words | Says if they are true (T12-e) |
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
| `answer_shown` | Both numbers of a question are named in the same explanation, or across several |
| `same_numbers`, `pair_used_twice` | Not a question, or one that was already answered |

What has the wrong shape (a field too many, six questions, a number of 13) is refused before, by `asking`: see [gateway](gateway.md).

## Keep a draft

`PostgresDrafts.ask(adult, child, language)` gives the last draft of the child, or adds one and its job `write_lesson` when there is none or when the last
one failed. `last` only reads. Both give nothing to a child and to another family.

1. The two choices of the adult, pace and first help, are copied in the draft at once. What they change later is for the next one.
2. The worker takes the job in a loop of its own, and sends each order through its [receipt](budgets.md).
3. The lesson is written once, in the transaction that ends the job. Its explanations then name their source, such as `fact:more-parts`.

| `failure` | Why | What helps |
|---|---|---|
| `unavailable` | The gateway or the provider did not answer three times, in about half a minute | `docker compose ps gateway`, then [providers](providers.md) |
| `needs_evidence`, `not_usable`, `refused`, `incomplete`, `unknown` | See [the writer](prompts/writer.md#what-comes-back) | Ask again. It is paid again |
| `family_budget_spent`, `budget_spent` | A [ceiling](budgets.md#the-two-ceilings) is reached | Wait, or raise it |
| `draft_gone` | The child was erased in the meantime | |
| `access_ended`, `worker_lost`, `broken`, `order_changed` | See [the jobs](../data/database.md#read-the-jobs) and [the receipts](budgets.md) | |

## Known limits

- Checked does not mean true. "The more parts, the longer each one" passes.
- Words of numbers are known in French and in English only. Another language needs its words in `WORDS` first.
- `answer_shown` also refuses sentences that only describe the drawing. It is the price of a check that code can do.
- A lesson from a draft can use a pair of the [worksheet](../design/worksheet.md), so its paper version needs a look (T12-g).
