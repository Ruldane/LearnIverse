# Evidence per area

Cards are in `references/blueprint/v1/`. Reviewers are in `.claude/agents/`. Paths under `src` mean
`apps/backend/src/learniverse`.

| # | Area | Card | Reviewer |
|---|---|---|---|
| 1 | System architecture | s03, s04 | system-architect |
| 2 | AI architecture and Deep Agent | s13, s14, s21b | ai-engineer, deep-agent-engineer |
| 3 | Context and tokens | s12, s21c | ai-engineer |
| 4 | Retrieval quality | s12, s20 | rag-engineer |
| 5 | MCP parity | s08b | mcp-engineer |
| 6 | Database | s07 | database-engineer |
| 7 | Frontend and design | s15 | ux-designer |
| 8 | Security and learner privacy | s18 | security-privacy-reviewer |
| 9 | Docker reproducibility | s19 | devops-engineer |
| 10 | Duplication and coupling | s04, s06 | system-architect |
| 11 | File size | s06 | system-architect |
| 12 | Tests and documentation | s20, s23 | qa-engineer, documentation-writer |
| 13 | Technical debt | s06 | system-architect |
| 14 | Provider costs | s13, s21 | ai-engineer |
| 15 | Fresh clone | s19, s23 | documentation-writer |

An agent with write tools is told in its mission: "review only, write nothing".

## What to collect

1. **System.** Run the `boundaries` check. Follow one real request from transport to database. Look for a rule in a route, a
   module writing in another module's table, a model or PDF call inside an open transaction.
2. **AI.** List every place that calls a provider: only the gateway may. For each graph, find the ceilings and who enforces
   them. For the Deep Agent, print the effective tools of each role and compare with the allowed list.
3. **Context.** Take one compiled context: token count per block, trust level, exclusions. Rights are checked before ranking,
   caching and logging. No private note outside its subject.
4. **Retrieval.** Is the filter applied before `LIMIT`? By workspace, and also by profile and grant? Recall at 8 per
   language, with the denominator. No labeled set means "quality not measured", never an estimate.
5. **MCP.** Compute the difference between `agent_callable` actions and exposed tools. Look for skipped parity tests,
   hand-written tool lists, and schemas that differ.
6. **Database.** For each table with `workspace_id`: row level security enabled, forced, policy with `USING` and
   `WITH CHECK`, runtime role without bypass. Security that is enabled but not forced is High. PostgreSQL applies `USING`
   to writes when `WITH CHECK` is absent: prove a leak before reporting it. Apply all migrations to an empty base. Read the plan of the main queries.
7. **Frontend.** Compare two learner experiences in grayscale at 360 and 1440 px: layout, gesture, navigation, progress.
   Keyboard only path. States for error, offline and revoked access.
8. **Security.** Search the code, the Compose files, the build context and the Git history for secrets. For each service,
   list the secrets it receives and compare with the plan. List every outgoing request and its consent. Look for learner text
   in logs. Published ports are bound to 127.0.0.1.
9. **Docker.** `docker compose config --quiet`. Pinned images, frozen lockfiles, non root user, health checks. Start
   on an isolated project name with empty volumes, then stop only what you started.
10. **Coupling.** The same business rule in two places, an abstraction with one use and no effect boundary, a cycle.
11. **Size.** Run the `lines` check. If it does not exist, count with `git ls-files`. Report the largest file even below limits.
12. **Tests and docs.** Skipped tests with their reason. For three critical rules, break the rule and see whether a test
    fails, then restore. Links resolve. Each claim in the status has a command.
13. **Debt.** `TODO`, `FIXME`, disabled rules, dead code, dependencies with a known vulnerability or without a user.
14. **Costs.** Reservation before a call and reconciliation after it. Two concurrent calls on the last credit. Dated prices.
    Work that a deterministic function could do.
15. **Fresh clone.** Clone into a new folder and follow `docs/runbooks/fresh-clone.md` word for word. Note each missing step.
