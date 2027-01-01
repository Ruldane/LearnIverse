# 0042: A ceiling is in money

- Date: 2027-01-01
- State: Accepted
- Ticket: [T11-f](../tickets/T11/T11-f.md). It changes one point of [ADR 0038](0038-a-call-is-written-before-it-is-sent.md)

## Context

The ceilings of ADR 0038 are in tokens. A written token costs five times a read one with Claude Opus 5.6, and the same token costs forty times less with
another model. So a ceiling in tokens says nothing about a bill, which is what the owner has to decide.

## Options

| | Ceilings in tokens | In money, next to the ones in tokens | In money only |
|---|---|---|---|
| What the owner decides | A number without meaning | Two numbers, one without meaning | Dollars for a day |
| A new model | The same ceiling costs something else | Its price | Its price |
| When a price is wrong | Nothing changes | The tokens still stop it | The ceiling is wrong, until the one at the provider |

## Decision

In money only. Nothing used the ceilings in tokens. The tokens stay written on each receipt.

- **The unit is a millionth of a dollar**, a whole number. A price of 4 dollars for a million tokens is then 4 for one token.
- **The prices are a table in the code**, with the day when they were read. They change rarely, and a change is then reviewed and tested.
- **Who asks does not know the model**, because only the gateway chooses it. So the most is counted with the dearest price of the table.
- **A model without a price counts at the most.** An answer that is paid for is never lost because of a count.
- **The ceiling at the provider stays the last one.** Ours is an estimate: it cannot see a tax, a price that changed, or another use of the same key.

## Consequences

A dear model in the table makes the most higher for everybody, even where a cheap one answers. It counts only until the answer.
The prices suppose the usual way of Anthropic. A workspace that keeps the processing in the United States pays 10 % more, and its table must say so.
Migration: 0026 adds three columns, and replaces two functions that no job calls yet. Rollback: previous commit, which ignores them.
Failure path: as in ADR 0038.

## Revisit when

Two models with very different prices are in use together: who asks would then have to say which one it may get.
