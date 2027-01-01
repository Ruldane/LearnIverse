# The writer of a lesson

State: a [job](../lesson-drafts.md#keep-a-draft) calls it, with the invented provider. It was never run with a real model: that is T12-g.
Decision: [ADR 0045](../../adr/0045-a-refused-draft-is-asked-again-once.md). Code: `ai/writer/writing.py`. Files: `ai/prompts/writer/v1/`.

```python
told = await Writer().write(step, wanted("fr", "steady", None), passages)
```

`step("write")` and `step("repair")` give the gateway for one order each. In a job they come from `Accounts.step`, so each one has its
[receipt](../budgets.md).

## What comes back

| Result | When | What who asks may do |
|---|---|---|
| `Drafted` | Code accepts the draft | Keep it, and show it to an adult. Never to a child directly |
| `needs_evidence` | No passage fits, or the model says that the material is not enough | Say it. Another passage may help |
| `not_usable` | Two wrong drafts | Keep the written lesson |
| `refused`, `incomplete`, `unknown` | As the [gateway](../gateway.md) says | The same as for any order |
| `unavailable` | Nothing was done for this order | Try later |

## What is sent

What goes in comes from closed choices and from passages: [context](../context.md). What may come back is in [lessons that a model writes](../lesson-drafts.md),
inside one field, `lesson`, that can be null. An order takes 8,688 tokens at most with our facts, and 12,387 with four pages
and a repair, answer included.

A repair is the same order with a few sentences at its end. They say which rules were broken, and never what the model wrote: a passage can have given it
orders, and its words would then come back as ours.

## Change the rules

1. Write a case that fails, in `cases/`. It has the choices, the passages, invented answers, how it ends, and what a person looks for.
2. Change `system.md`, or a sentence of `ai/context/wanted.py` or `ai/writer/repairs.py`.
3. Change the version in `manifest.toml`. Add a line on top of `CHANGELOG.md`, with the digest that the test shows.
4. Run `backend-checks`. Then compare both versions with a real model on the same cases, and write the result and its cost in the history.

## Known limits

- Invented answers show what code does. They do not show that the rules are good.
- Code does not see a lesson in the wrong language, nor an explanation that talks about the child. A person looks for both.
- The rules ask to repeat no name that a page holds. Code does not check it: it does not know what a name is.
- The rules ask for one number at most in all the explanations. Code refuses only what gives an answer away.
- What a model thinks counts in its 3,000 tokens. If real answers are cut, this is the first figure to look at.
