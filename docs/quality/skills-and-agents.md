# Skills and agents

Files: `.claude/skills/<name>/SKILL.md` and `.claude/agents/<name>.md`. The `assets` check refuses an entry that is missing
here, incomplete, or that preloads an unknown skill. A valid shape does not prove a good behavior: see the last column.

## Project skills

| Skill | Open it when | Behavior test |
|---|---|---|
| `architecture-audit` | An audit or a health check is requested | Yes, see [audit-skill-evaluation.md](audit-skill-evaluation.md) |
| `learniverse-system-design` | A boundary, service, storage or dependency changes | Used in T01, T01-d, T02-b, T05-a and T05-c, effect not measured |
| `ai-system-design` | A model call, prompt, tool or agent graph changes | Not yet, first use in T11 |
| `context-engineering` | Something enters or leaves a model context | Not yet, first use in T10 |
| `interaction-design` | A screen, universe or activity block changes | Used in T01-c, T04-a to T04-c, T06-b to T06-e, effect not measured |
| `mcp-contracts` | An action, tool, scope or approval changes | Used in T03-a to T03-c, T04-b, T04-c, T05-b, T06-a, T06-c to T06-e, effect not measured |
| `data-architecture` | A table, policy, migration or job queue changes | Used in T02-a to T02-d, T04-a to T04-c, T05-a to T06-a, effect not measured |
| `curriculum-review` | A source, country, program or alignment changes | Used in T04-b, T06-a and T06-e, effect not measured |
| `small-diff-review` | A slice is ready | Used in T01-b, effect not measured |
| `privacy-review` | A child, consent, provider or export is concerned | Used in T01-a, T02-b to T04-c, T05-c and T06-a, effect not measured |

## Project agents

| Agent | Writes | Main skill |
|---|---|---|
| `system-architect` | No | learniverse-system-design |
| `backend-engineer` | Yes | small-diff-review |
| `frontend-engineer` | Yes | interaction-design |
| `ux-designer` | No | interaction-design |
| `ai-engineer` | Yes | ai-system-design, context-engineering |
| `deep-agent-engineer` | Yes | ai-system-design, context-engineering |
| `rag-engineer` | Yes | context-engineering, curriculum-review |
| `database-engineer` | Yes | data-architecture |
| `mcp-engineer` | Yes | mcp-contracts |
| `devops-engineer` | Yes | learniverse-system-design |
| `security-privacy-reviewer` | No | privacy-review |
| `qa-engineer` | Tests only | small-diff-review |
| `documentation-writer` | Documents only | none |

An agent that does not write has no edit tool, but it has a shell to run the checks. The shell could write: its restraint
is an instruction, not a barrier. The barrier is the coordinator reading the diff.

## General skills worth reading when installed

They live on the developer's machine, not in this repository. The project must work without them.

| Topic | Skill names seen on the first machine | Read during T00 |
|---|---|---|
| System design | `system-design`, `ddia-systems`, `clean-architecture`, `release-it` | `system-design` |
| Agents | `deep-agents-core`, `deep-agents-orchestration`, `deep-agents-memory`, `langgraph-persistence`, `langgraph-human-in-the-loop` | no |
| Retrieval, evaluation | `langchain-rag`, `eval-engineering` | no |
| MCP | `mcp-builder` | no |
| PostgreSQL | `supabase-postgres-best-practices` | no |
| Interface | `frontend-design`, `impeccable`, `application-ui`, `design-system` | no |
| Method | `superpowers:test-driven-development`, `superpowers:writing-skills`, `mattpocock-skills:writing-for-agents` | all three |

Decisions they led to in T00: every check was written after its failing test, the audit skill was measured against agents
without it, and contracts are stated as positive recipes with a completion criterion.
