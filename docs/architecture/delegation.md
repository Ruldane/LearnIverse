# Delegating work to development agents

Source: blueprint card [s21c](../../references/blueprint/v1/s21c.md). This page is about agents that build the
software. The agents that teach live in the product and share no data, tool or secret with these.

## Decide first

| Situation | Do |
|---|---|
| Label, typo, one file | Work in the main session |
| A question whose answer needs many files | One read-only agent |
| New action or boundary | Contract first, by one owner. Then backend and frontend in parallel on the frozen contract |
| Two slices that touch the same file, migration, contract or lockfile | One after the other |

At most two agents write at the same time, each in its own worktree. Reviewers never write.

## Mission sheet

Give this to the agent, stored in the ticket when the work lasts longer than one session.

```yaml
task_id: T08-b
base_ref: "short commit"
agent: backend-engineer
goal: "Reject an OCR correction made against an outdated revision."
read_first: [AGENTS.md, docs/api/imports.md]
write_scope: [apps/backend/src/learniverse/modules/ingest/application/]
frozen_contracts: ["HTTP 412 revision_conflict"]
forbidden_changes: ["schema migration"]
acceptance: ["existing correction survives a stale update"]
context_budget: {initial_files: 6, handoff_words: 180}
```

## Return format

Every agent returns these fields and nothing else: `status` (done, blocked, needs_coordination), `findings`,
`changed_paths`, `checks` (command and outcome, skipped ones named), `risks`, `next`.

An agent that needs a wider write scope or a change to a frozen contract stops and returns
`needs_coordination`. The coordinator decides.

## What the coordinator verifies

1. The base commit is still current. If not, replay the test before accepting.
2. The diff stays inside the write scope.
3. The checks run again in the main checkout. An agent report is a claim, not a proof.
