# 0045: A refused draft is asked again once, without what the model wrote

- Date: 2027-01-01
- State: Accepted
- Ticket: [T12-c](../tickets/T12/T12-c.md)

## Context

Code refuses a draft that gives an answer away or names a source that it invented ([ADR 0043](0043-a-model-proposes-words-and-pairs-of-numbers.md)).
A second try often succeeds, and is paid. The prompt will change, and a change has to be seen.

## Options for a refused draft

| | Stop | Send the draft back with its faults | Ask again with the rules that were broken |
|---|---|---|---|
| Cost | One call | Two calls, the second one longer | Two calls |
| Words of a model in our instructions | None | Yes: a passage that it obeyed comes back as if we said it | None |
| What was good in the draft | Lost | Kept | Lost |

## Decision

- **Ask again, once.** The second order is the first one, then one sentence of ours for each rule that was broken.
- **Nothing that the model wrote is in it.** A wrong shape is told by its place and its kind, ten at most. A name that the model invented is a `?`.
- **Only a wrong draft is repaired.** A refusal, a cut answer, a provider that is away or an unknown end stops there.
- **The answer is `lesson`, or null** when the material is not enough. One field cannot contradict itself, and both providers accept this shape.
- **Rules are files**, in `ai/prompts/writer/v1`, with the cases that go with them. The manifest is TOML: Python reads it without a new library.
  It has only what code uses. The plan had more fields (owner, tools, suite), and nothing would have read them.
- **The history holds a digest** of all that is asked: rules, sentences of the choices, and shape.

## Consequences

A test sees a word that changed without a line in the history. It cannot see somebody who edits an old line: a person reads that in the diff.
Invented answers show what code does with them. They say nothing of what a real model writes: that is measured in T12-g.
Failure path: after two wrong drafts there is no lesson, and the written one is still there.

## Revisit when

Real drafts are often refused twice, or the second one is as wrong as the first.
