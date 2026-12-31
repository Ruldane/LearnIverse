---
name: architecture-audit
description: Use when asked for an audit, a health check, a technical debt review or a "where do we stand" on Learniverse, before a milestone, a pilot or a handover, or when the project status is doubted. Also for "audit d'architecture", "fais un audit", "dette technique".
argument-hint: "[area or path, default: everything] [report-only]"
---

# Architecture audit

Compare what the repository proves with what the plan requires and what the status claims. An audit finds, reproduces,
records, then fixes one verified defect at a time. Report to the owner in French. Write repository files in English.

## Inputs

- `AGENTS.md`, `docs/status.md`, `docs/tickets/roadmap.md`, `docs/architecture/`, `docs/adr/`.
- The blueprint cards listed for each area in [references/areas.md](references/areas.md). Open a card when you audit its
  area, not before. Missing cards and templates make one finding together, and their areas are marked "partly". Audit it against
  the rules you can read, and never reconstruct the missing text.
- Arguments: an area or path narrows the audit. `report-only` stops after step 5.

## Steps

### 1. Freeze the starting point

Record the commit, `git status --short`, and the result of every existing check and test, including skipped ones. Files with
uncommitted edits belong to someone: read them, never edit, stage or stash them. Work on a branch `audit/<date>`. It stays
unmerged: merging is the owner's decision.

### 2. Decide what can be audited

For each lot in the status, compare the claim with evidence you can replay.

| Lot state | How its content is treated |
|---|---|
| Claimed done or in progress | Audited. A missing piece is a finding |
| Not started | **Not a finding.** One line in the coverage table: "not started, lot Txx" |
| Claimed done, or evidence quoted, that cannot be replayed | One finding of kind `drift` for each lot. The status goes back to "in progress", or "not started" when nothing exists. That closes the finding: the missing work belongs to its lot, not to an audit ticket |

### 3. Review the 15 areas

[references/areas.md](references/areas.md) gives the evidence to collect for each one. Delegate independent areas to the
read-only agents named there when delegation is available, at most four at once, each with its card, its paths and the finding
format. Otherwise go through the areas in order. Done when each area has a verdict in the coverage table.

### 4. Reproduce, then rate

Reproduce each suspicion about behavior with a command, a failing test or a query on synthetic data. One that cannot be
reproduced is reported as `unconfirmed`, with the missing means. It is never fixed. A written rule broken in plain sight
(forbidden import, file length, secret given to a service) is confirmed by its file and line.

Rate the effect once the code is used as designed, even if nobody calls it yet. Add `latent` when nothing calls it.

| Severity | Rule | Examples in this project |
|---|---|---|
| Critical | A person can read, change or receive what is not theirs, a secret is readable by the wrong process, or data is lost | Missing row level security, a query without workspace or grant filter, a provider key given to `api`, an answer key in a learner payload |
| High | A product invariant is broken, or a proof is false | Action absent from MCP, skipped parity test, status claiming a test that does not run, rights filtered after the top results, migration that fails on an empty base |
| Medium | Change becomes risky or slow | Forbidden import, file above 400 lines, missing test on a rule, clone that cannot be reproduced |
| Low | Friction | File between 301 and 400 lines, unpinned development image, outdated comment |

When two rows match, take the higher one. A deadline or a small fix never changes a severity.

### 5. Record

Write `docs/quality/audits/<date>.md` with the coverage table and one block per finding, most severe first:

```markdown
### A03. High, latent: goal_create has no MCP tool
Kind: defect | drift | unconfirmed
Where: apps/backend/src/learniverse/transports/mcp/register.py:3
Rule: blueprint s08b, parity
Evidence: `command` and the decisive line of its output
Effect: what a person experiences
Fix: smallest change
Ticket: docs/tickets/audit-<date>/A03.md, or "to fix now", replaced by the commit in step 7
```

Each finding that stays open gets its own ticket file, in the format of `docs/tickets/README.md`, that someone can take
without reading the others. State real dependencies only.

### 6. Fix, one finding at a time

Take confirmed findings from Critical to Low. Fix one now when all four are true: the change is local, it alters no public
contract or product behavior that the plan does not already require, a regression test can prove it, and rollback is a single
revert. A move of modules, a new service, a split of a large file or an unclear intent becomes a ticket.

When the suite cannot run the real system, a test that reads the SQL or Compose file is accepted. Call it `static` in the
evidence and name the runtime proof still missing.

Commit the audit record and the tickets first. For each fix, in this order: regression test that fails, smallest change,
that test passes, all checks and tests, **one commit holding this finding only**. If another test breaks, revert and open a
ticket. A last commit adds the evidence and the fix commits to the audit file.

### 7. Close

Correct `docs/status.md`, the architecture pages that no longer match, and the handoff. Replay all checks a last time.
Return to the branch of step 1, then compare `git status` with it: the owner's edits are still there, untouched.

## Output

The report in French, in this order:

1. Verdict in two sentences: what can be relied on today, and the most serious open problem.
2. Open Critical and High findings, with id, `file:line`, effect and ticket.
3. Fixed findings, with severity, commit and test.
4. Count of Medium and Low findings, with a link to the audit file.
5. Coverage of the 15 areas: audited, partly, not started (lot), with the reason.
6. The audit branch, and the command to merge it. Checks before and after, skipped and unexecuted ones named. What was not verified, and why.

## Failure scenario

- One check cannot run: name it in the report and continue with the others.
- No check can run (no Docker, no network): continue by reading, mark every finding that needed execution as `unconfirmed`,
  fix nothing, and say so in the first sentence of the report.
