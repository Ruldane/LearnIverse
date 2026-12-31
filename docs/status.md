# Status

Updated: 2026-12-31. States: not started, in progress, done. "Done" means that the evidence can be replayed.

## Now

| | |
|---|---|
| Active lot | T01, bootstrap and health |
| Next eligible ticket | [T01-b](tickets/T01/T01-b.md), health endpoint of the API |
| Handoff | [T00 and T01-a](handoffs/T00.md) |
| Application | Does not exist yet. Nothing to open in a browser |

## Tickets

| Ticket | State | Evidence |
|---|---|---|
| [T00-a](tickets/T00/T00-a.md) | in progress | Links resolve. Continuity of a clone not tested yet |
| [T00-b](tickets/T00/T00-b.md) | done | Tests pass. A 401 line file and a forbidden import were refused on this repository |
| T00-b2 | done | 28 cards and an index, content identical to the source |
| [T00-c](tickets/T00/T00-c.md) | in progress | Invariants checked. Reading test by an agent not run yet |
| [T00-d](tickets/T00/T00-d.md) | in progress | Shape checked. [Audit skill evaluation](quality/audit-skill-evaluation.md) not finished |
| [T01-a](tickets/T01/T01-a.md) | done | Run twice for real on Windows, digests identical |
| [T01-b](tickets/T01/T01-b.md) | not started | |

T02 to T24: not started. Order and dependencies: [roadmap](tickets/roadmap.md).

## Waiting for the owner

None of these blocks T01. The full list is in [risks](architecture/risks.md).

| Decision | Needed before |
|---|---|
| R1: what the tutor does when a child discloses distress or danger | T12 |
| R4: who validates curricula and teaching quality | End of T09 |
| R11: where the repository and its CI are hosted | T01-d can be written, not executed |
| R12: security contact and software license | Sharing the repository |
