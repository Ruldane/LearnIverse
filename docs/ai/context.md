# What is sent to a model

State: a [job](lesson-drafts.md#keep-a-draft) sends the order of a lesson, to the invented provider only: [T12](../tickets/T12/README.md).
Decision: [ADR 0044](../adr/0044-what-is-sent-has-no-place-for-a-child.md). Code: `ai/context/wanted.py` and `ai/context/compiler.py`.

```python
result = compiled(prompt, wanted("fr", "steady", None), passages, LessonDraft, request_id)
```

`result.order` goes to the [gateway](gateway.md) through [the receipts](budgets.md). `result.trace` stays with us: `handles` says which passage is `ev_1`.

## Blocks

| Block | Comes from | Ceiling in bytes | When there is no room |
|---|---|---|---|
| Rules | The prompt, written by us | What the others leave | Nothing is sent: it is a defect |
| Choices | Language, pace and first help, each one a sentence of ours | The same | The same |
| Shape of the answer | The class that will check it | The same, 1,911 today | The same |
| Evidence | Passages, the most useful first, 8 at most: four facts, then the [pages](pages-in-a-lesson.md) to which an adult agreed, 3,000 at most | 3,800 | Left out whole. The next one can still enter |
| What a provider adds | `OVERHEAD` | 1,000 | |
| Answer | `most_output_tokens` of the prompt | 3,000 planned | |
| **All together** | | **14,000** | |

Bytes are never under the real tokens. The largest order takes 8,688 with the facts alone, 11,784 with
four pages, and 12,387 when it is repaired. The plan gave 12,000: T12-f raised it, so that no agreed page is left out.

## What never enters

A nickname that we hold, a family, a grade, a document or its name, the minutes that an adult chose, the `source` of a passage. `Wanted` has only closed lists, and a
new field breaks a test. The pace is written as advice on the explanations: a word about the child could come back in the lesson.

## Evidence

`modules/lessons/content/facts.<language>.json` holds four facts on unit fractions. An agent wrote them and no teacher has read them (risk R4).
To add one: a name that never changes, in each language, then run the tests. Official programs are not evidence here: no lesson claims one.
A page of the child comes after the facts, once an adult said yes to its words. Its handle is `page_1`, never `ev_1`. It can hold a name: no code finds it,
the adult looks for it before. See [pages from school in a lesson](pages-in-a-lesson.md).

## When nothing is sent

| What is raised | Why |
|---|---|
| `NoEvidence` | No passage, or none that fits. The written lesson is still there |
| `ValueError` | Rules, choices and shape pass the budget alone. Shorten the prompt |
