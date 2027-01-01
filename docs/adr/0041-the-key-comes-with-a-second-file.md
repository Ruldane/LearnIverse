# 0041: The key and the way out come with a second file

- Date: 2027-01-01
- State: Accepted
- Ticket: [T11-e](../tickets/T11/T11-e.md)

## Context

[ADR 0037](0037-one-process-asks-a-provider.md) left two things for the day of the first key. The gateway needs the key and the Internet. And nothing
proves who calls: on Linux, a program of the same computer can reach the address of a container, and each call is paid.

## Options for the key

| | One file, chosen by `AI_PROVIDER` | A second Compose file |
|---|---|---|
| A computer without a key | Does not start, or needs an empty file | Nothing changes |
| The invented provider | Runs next to a key and a way out that it does not need | Has neither |
| A test that starts the application | One variable away from a bill | Must name the second file |
| To type | One setting | A longer command |

## Options for the proof

| | The network alone | A shared secret | A certificate for each side |
|---|---|---|---|
| A local program on Linux | Can call | Cannot | Cannot |
| To run | Nothing | One file, made by `bootstrap init` | A small authority, and dates of end |

## Decision

- **`infra/compose/anthropic.yaml` holds all that is real**: the name of the provider, the model, the key and the network with a way out. Without it,
  the gateway is as before.
- **Who asks sends a shared secret**, compared in constant time, before the order is read and before it takes a place. It is a password of this
  computer, made by `bootstrap init`. A wrong one is `not_allowed`: nothing was sent.
- **A secret is read from a file, once, at the start.** One line, of 32 characters or more. An error names the file only.
- **The model is one of a short list** in the code. Another one may think, refuse or count in another way: it is tried, then added.
- **The way out is not filtered.** The code knows one address, and a test holds it. A filter by name would need one more process. The gateway
  sees only orders, which hold nobody.

## Consequences

One more range of addresses (R10). One more local password: a copy that exists runs `bootstrap init` again.
To change the key: replace the file, then start the gateway again. The old one stays valid until it is withdrawn at Anthropic.
Failure path: [providers](../ai/providers.md). Migration: none. Rollback: previous commit.

## Revisit when

The application leaves this computer: the two sides would then need an encrypted link. Or a second process calls: each one should have its own secret.
