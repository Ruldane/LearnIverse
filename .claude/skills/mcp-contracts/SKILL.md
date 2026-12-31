---
name: mcp-contracts
description: Use when adding, changing or removing a Learniverse catalog action, an MCP tool, a scope, an approval or an HTTP action route, or when a parity test fails.
---

# MCP contracts

One catalog, three projections: HTTP, MCP and the tutor. A tool is never written by hand.

## Inputs

The ticket, [docs/mcp/scope.md](../../../docs/mcp/scope.md), blueprint card `s08b`, the role matrix, and the installed
`mcp-builder` skill for protocol details. Check the pinned SDK documentation before using an API.

## Steps

1. Declare the action: name, version, input and output models, scopes, risk, consent purposes, cost class, audit kind,
   handler, `agent_callable`.
2. Write the parity test first: visible actions for a role equal the paginated tool list, with equal schemas.
3. Play one success, one refusal and one invalid input through the dispatcher and through a real MCP client.
4. Replay a mutation with the same request id on the other channel. One effect, and the rights are checked again.
5. For a sensitive action, prove that the approval is bound to the exact parameters and works once.
6. Check that identity comes from the session. `actor_id` and `workspace_id` in arguments are never authority.
7. Check that text output carries no answer key and no internal error detail.

## Output

Action, tests, `docs/mcp/tools/<family>.md`, and a compatibility note. A non callable action is added to the exclusion
table with its reason.

## Failure scenario

A parity test is flaky or slow and someone marks it as skipped. A skipped parity test blocks the merge like a failing one.
