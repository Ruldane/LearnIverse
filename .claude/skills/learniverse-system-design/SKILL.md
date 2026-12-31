---
name: learniverse-system-design
description: Use when a Learniverse change adds or moves a service, process, module boundary, data flow, queue, storage or external dependency, or when an ADR is needed.
---

# Learniverse system design

A general `system-design` skill covers estimation and option comparison. Read it when it is installed.
This skill adds what is specific to this repository.

## Inputs

The ticket, [context](../../../docs/architecture/context.md), the
[module map](../../../docs/architecture/module-map.md), and the ADR that already covers the area.

## Steps

1. State the behavior a user can observe, the boundary that changes, and what is out of scope.
2. Trace one happy path and two failures. One is a retry after a timeout. The other is an access right revoked
   while the work is running.
3. Name the owning module, the consistency needed, the expected traffic and the cost driver. Label each number
   measured, stated or assumed.
4. Compare two designs that would both work, one of them being "no new component".
5. Keep the simplest design that meets the stated targets. Name what is given up.
6. List the effects on HTTP, actions, MCP tools, events, migrations and `dependency-rules.md`.
7. Write the acceptance test, the signal to watch and the rollback before any code.

Done when a reader can overturn the decision by contradicting one named input.

## Output

An ADR from `docs/adr/0000-template.md`, a row in `docs/adr/README.md`, a Mermaid diagram only if a boundary
moved, and tickets small enough for one diff each.

## Failure scenario

The proposal adds a broker or a cache "for scale" with no measurement. Stop: record the threshold that would
justify it in "Revisit when" and keep the current design.
