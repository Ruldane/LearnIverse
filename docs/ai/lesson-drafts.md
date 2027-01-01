# Lessons that a model writes

State: the shape and its checks exist. Nothing asks a model for a lesson yet: [T12](../tickets/T12/README.md) says what comes next.
Decision: [ADR 0043](../adr/0043-a-model-proposes-words-and-pairs-of-numbers.md). Code: `modules/lessons/application/drafts.py`.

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

## Known limits

- Checked does not mean true. "The more parts, the longer each one" passes.
- Words of numbers are known in French and in English only. Another language needs its words in `WORDS` first.
- `answer_shown` also refuses sentences that only describe the drawing. It is the price of a check that code can do.
- A lesson from a draft can use a pair of the [worksheet](../design/worksheet.md), so its paper version needs a look (T12-g).
