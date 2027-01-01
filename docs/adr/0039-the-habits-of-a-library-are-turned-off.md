# 0039: The habits of a provider's library are turned off

- Date: 2027-01-01
- State: Accepted
- Ticket: [T11-c](../tickets/T11/T11-c.md)

## Context

[ADR 0037](0037-one-process-asks-a-provider.md) asks a provider once and gives a name to each thing that can happen. The library of Anthropic is
made for another use. By itself, it tries three times, follows redirections, reads its key, its address and its headers in the environment, and
writes the whole request in its log when it is asked for details.

## Options

| | Plain HTTP | The official library, as it is | The official library, with its habits turned off |
|---|---|---|---|
| One order, one request | Yes | Up to three | Yes |
| Follows the changes of the provider | By hand | Yes | Yes |
| Writes our shapes in the form that is accepted | By hand | Yes | Yes |
| What can surprise us after an update | Nothing | Everything above | A new habit. One test per habit |

## Decision

The official library, pinned by the lockfile, with each habit turned off where the class is made, and one test for each.

- **The name of an outcome follows the money.** An HTTP error that refuses the request before a model runs is `unavailable`. The documentation
  says so for a schema that waits (429, 529). For the other refusals it is our reading, to be compared with the bill at the first real call (T11-e).
  500, 504, 408, 409 and anything new are `unknown`.
- **400 is not always our defect.** A spending limit that the owner sets at Anthropic comes back as 400, without a code. So `not_accepted` is an
  outcome that somebody looks at, and not an `OrderRefused`.
- **Only `end_turn` is `ok`.** A stop reason that appears tomorrow is `incomplete`: its tokens are counted and its text is not used.
- **No other model after a refusal.** Anthropic offers it, as a beta, and its own guide advises it. Here a refusal about a lesson for a child is an
  answer: it is told. Another model would also not be the one that the receipt names.
- **The tokens of a refusal are counted** as they are told. Some are not billed, no field says which, and the list can change.
- **The material is JSON.** A text cannot close its own frame and pass for an instruction, and its size is the one that the receipt counted.
- **The effort is written**, because its default changes from one model to another. `medium` until T12 measures lessons.

## Consequences

Four more libraries in the image of the backend. Only `adapters/providers` may import this one, and a check refuses the others.
Claude Opus 5.6 keeps what it receives for 30 days, and cannot be used without that. Claude Sonnet 5.6 has no such condition. The model is a choice
of the owner, before the first text about a real child.
Failure path: the table of [providers](../ai/providers.md). Migration: none. Rollback: previous commit.

## Revisit when

An update of the library breaks one of these tests, or an answer has to be shown while it is written.
