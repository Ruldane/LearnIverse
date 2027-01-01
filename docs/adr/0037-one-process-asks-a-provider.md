# 0037: One process asks a provider, and silence has a name

- Date: 2027-01-01
- State: Accepted
- Ticket: [T11-a](../tickets/T11/T11-a.md)

## Context

From T12, a model writes lessons. A provider outside is paid for each call, receives what it is sent, and can refuse, stop in the middle, or
stay silent. A call that is silent may have been billed (R7). The plan asks for one gateway, which alone reads the keys.

## Options

| | A library in the worker | A process of its own |
|---|---|---|
| Who can read a key | The worker, which also holds a password of the database | The gateway only, which holds nothing else |
| Way out to the Internet | For the process that handles the documents of children | For a process that sees only what it is given |
| A defect in the library of a provider | In the worker | In a process without data |
| To run | Nothing more | One container, one network |

## Decision

A process of its own, from the image of the backend. Its rules are in `ai/gateway`, both ends of the wire in `adapters/gateway`, and each
provider in `adapters/providers`.

- **The order is closed.** A purpose, a prompt with its version, instructions, material, the shape of the answer, a ceiling. Anything else is
  refused. There is no place for a provider, a model, an address, a name or a child.
- **Instructions and material are two fields.** What was read in a document is never in the first one.
- **A purpose is a line in a table of the server**, with its ceilings and its time. T12 adds the first real one.
- **Five outcomes, none of them an error.** `unavailable` says that nothing was done, with a reason from a list: a job may try later.
  `unknown` says that the order may have been received: nothing tries again by itself. When in doubt, it is `unknown`.
- **The gateway never tries twice and never changes provider.** The jobs of [ADR 0016](0016-a-job-is-finished-by-its-last-claim.md) already try
  later. Two layers would multiply calls that are paid.
- **The shape is checked by who asked**, with the same class that made the schema. What is wrong is told by place and kind, without the words.
- **The first provider is invented.** It answers from a table, costs nothing, and names itself `fixture` so that nobody takes it for a model.
- **It is not started with the application**, because nothing uses it. T12 puts the worker on its network and starts it.

## Consequences

One more network with a declared range (R10), created only with the gateway.
Nothing proves who calls: today, only the command that tries it is on the network. When the gateway gets a way out and a key (T11-e), a local
program on Linux could reach its address, so it will ask for a proof before the first real key.
Failure path: see the five outcomes. Migration: none. Rollback: previous commit.

## Revisit when

An answer has to be shown word by word while it is written. This contract gives it in one piece.
