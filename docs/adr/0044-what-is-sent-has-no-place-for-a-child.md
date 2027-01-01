# 0044: What is sent to a model has no place for a child, and is counted in bytes

- Date: 2027-01-01
- State: Accepted
- Ticket: [T12-b](../tickets/T12/T12-b.md)

## Context

A lesson has to start where the adult said. What is sent leaves the computer for a provider, and is paid. The plan gives 12,000 tokens to a call, its
answer included. Only the gateway could ask a provider to count tokens, and that would already send the words.

## Options

| | A list of what to hide | An entry with closed choices only |
|---|---|---|
| What can leave by mistake | Each new field, until somebody thinks of hiding it | A field that somebody has to add here, with a test that breaks |
| Words of an adult | Cleaned, more or less | None: they were never written ([ADR 0013](0013-a-brief-is-closed-choices.md)) |

To count: a library of the provider, one for each and out of date with each model, or the bytes of the order, which are never under its tokens.

## Decision

- **The entry, `Wanted`, holds a language, a pace and a first help.** Each one is a closed list. It has no child, no family, no grade and no nickname.
- **A choice becomes one sentence of ours** in the instructions, about how to explain. It does not say that a child is late or ahead: an explanation
  could repeat it to them.
- **The minutes of the adult are not sent.** The number of questions is fixed, so they would change nothing.
- **A passage is material**, with a handle that we number. It never enters the instructions.
- **The budget is counted in bytes.** It is safe, and about three times too careful in French: about 600 words of evidence, enough for one idea.
- **Passages are left out whole**, the least useful ones first. A passage that is cut can say the contrary of what it said.
- **Evidence that is not there stops the lesson.** A model without material would write from what it remembers, and nobody could trace it.

## Consequences

The first evidence is four facts written by an agent. No teacher has read them (risk R4).
Two children with the same choices and the same passages get the same order. What a child did before comes with T13.
A page of a child can hold their name. So they were not evidence before T12-f: an adult now says yes to each one,
[ADR 0048](0048-a-yes-is-for-one-page-and-its-words.md).
Failure path: a defect of ours, or no evidence, and nothing is sent or paid. The written lesson is still there.

## Revisit when

A useful passage is often left out for lack of room: then count with the real tokens of a receipt.
