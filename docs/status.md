# Status

Updated: 2026-12-31. States: not started, in progress, done. "Done" means that the evidence can be replayed.

## Now

| | |
|---|---|
| Active lot | T02, database, sign-in and workspaces |
| Next eligible ticket | T02-c, access between workspaces. Its sheet is to be written. [T01-d](tickets/T01/T01-d.md) waits for a host (R11) |
| Handoff | [T02](handoffs/T02.md) |
| Application | A start page on `127.0.0.1:8080` where a fictional person signs in and out. Nothing to learn yet |

## Tickets

| Ticket | State | Evidence |
|---|---|---|
| [T00-a](tickets/T00/T00-a.md) | done | Runbook followed in a new clone. An agent without history found the next ticket, the check and the main risk |
| [T00-b](tickets/T00/T00-b.md) | done | Tests pass. A 401 line file and a forbidden import were refused on this repository |
| T00-b2 | done | 28 cards and an index, content identical to the source |
| [T00-c](tickets/T00/T00-c.md) | done | An agent refused a fictional ticket that broke a privacy rule. Not tested in a real Copilot session |
| [T00-d](tickets/T00/T00-d.md) | done | Shape checked. [Audit skill](quality/audit-skill-evaluation.md) compared in five runs. The other skills and the agents are not measured |
| [T01-a](tickets/T01/T01-a.md) | done | Run twice for real on Windows, digests identical |
| [T01-b](tickets/T01/T01-b.md) | done | 4 tests. Real container healthy, read-only, non root, no published port |
| [T01-c](tickets/T01/T01-c.md) | done | 19 component tests, 13 browser tests with the API running then stopped |
| [T01-d](tickets/T01/T01-d.md) | not started | Continuous integration. Written without being executed until R11 is decided |
| [T02-a](tickets/T02/T02-a.md) | done | 35 tests on a real PostgreSQL. Stop, restart and change of a password tried on the real stack |
| [T02-b](tickets/T02/T02-b.md) | done | 45 tests on sign-in and sessions, real journey with Keycloak in Chromium. Safari and Firefox not tried |

T02-c to T24: not started. Order and dependencies: [roadmap](tickets/roadmap.md).

## Waiting for the owner

None of these blocks T02. The full list is in [risks](architecture/risks.md).

| Decision | Needed before |
|---|---|
| R1: what the tutor does when a child discloses distress or danger | T12 |
| R4: who validates curricula and teaching quality | End of T09 |
| R11: where the repository and its CI are hosted | T01-d can be written, not executed |
| R12: security contact and software license | Sharing the repository |
