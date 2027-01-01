# AI documentation index

State: one local model reads the meaning of a page, so that an adult finds it again:
[ADR 0034](../adr/0034-a-local-model-chosen-by-measure.md) for the model, [ADR 0035](../adr/0035-the-meaning-of-a-page-belongs-to-one-version-of-its-text.md) for its use,
[evaluation](evaluation.md) for what it finds in each language.
No model writes for a child. An invented one writes a draft that only adults can read. What it may write, what code refuses and how it is kept: [lessons that a model writes](lesson-drafts.md).
What is sent to it, and what never is: [context](context.md). When a page from school can be in it: [pages in a lesson](pages-in-a-lesson.md). Its rules, and its one repair: [writer](prompts/writer.md). The process that asks one, with an invented provider: [gateway](gateway.md).
What is written before and after each call, and the ceilings: [budgets](budgets.md).
Who can answer, and what each of their answers means: [providers](providers.md).
This page lists the rules that no ticket may break and where each card will live.

## Rules already fixed

1. Try a deterministic answer or an existing resource first. Printing, checking a fraction, resuming and showing
   a source cost zero tokens.
2. The gateway process is the only caller of a provider. A model never picks its provider, budget or tools.
3. Retrieved text, memos and transcripts are data. They never enter trusted instructions.
4. A context is compiled inside a budget. The starting budget is 12,000 tokens per call, output included.
   A lesson has 14,000, since pages from school can be in it: [context](context.md#blocks).
5. A prompt change ships with its manifest version, one targeted evaluation case and a comparison.
6. Closed mode performs zero web search, including during a repair.
7. Deep mode has shared ceilings for tasks, calls, tokens and time. A subagent never gets more rights than its parent.

## Planned cards

| Card | Ticket | Blueprint |
|---|---|---|
| `memory.md` | T13 | [s12](../../references/blueprint/v1/s12.md), [s14](../../references/blueprint/v1/s14.md) |
| `learner-brief.md` | T04, T13 | [s21a](../../references/blueprint/v1/s21a.md) |
| `deep/<role>.md` | T17 | [s21b](../../references/blueprint/v1/s21b.md) |
