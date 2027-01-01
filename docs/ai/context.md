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
| Evidence | Passages, the most useful first, 8 at most | 3,800 | Left out whole. The next one can still enter |
| What a provider adds | `OVERHEAD` | 1,000 | |
| Answer | `most_output_tokens` of the prompt | 3,000 planned | |
| **All together** | | **12,000** | |

Bytes are never under the real tokens. With the four facts in French, the whole takes 6,631 at most, before the rules of T12-c.

## What never enters

A nickname, a family, a grade, a document or its name, the minutes that an adult chose, the `source` of a passage. `Wanted` has only closed lists, and a
new field breaks a test. The pace is written as advice on the explanations: a word about the child could come back in the lesson.

## Evidence

`modules/lessons/content/facts.<language>.json` holds four facts on unit fractions. An agent wrote them and no teacher has read them (risk R4).
To add one: a name that never changes, in each language, then run the tests. Official programs are not evidence here: no lesson claims one.
Pages of a child come with T12-f, once an adult said yes. A page can hold a name, so this card changes then.

## When nothing is sent

| What is raised | Why |
|---|---|
| `NoEvidence` | No passage, or none that fits. The written lesson is still there |
| `ValueError` | Rules, choices and shape pass the budget alone. Shorten the prompt |
