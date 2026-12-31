# 0002: Keep one home for skills and agents, with distinct skill names

- Date: 2026-12-31
- State: Accepted
- Ticket: T00-a

## Context

The blueprint places skills and agents in `.github/`. The owner asks for `.claude/skills/` and
`.claude/agents/`. Facts read on 2026-12-31:

- GitHub accepts project skills from `.github/skills`, `.claude/skills` or `.agents/skills`
  ([source](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills)).
- VS Code lists `.claude/agents` as a workspace location for agents in the Claude format
  ([source](https://code.visualstudio.com/docs/agents/reference/custom-agent-file-reference)).
- In Claude Code, a personal skill wins over a project skill with the same name
  ([source](https://code.claude.com/docs/en/skills)).

## Options

1. Two copies, one per client. Works everywhere, drifts silently.
2. One copy in `.claude/`, with `.github/` limited to short instruction files that point to it.

## Decision

Option 2. The blueprint skill `system-design` is named `learniverse-system-design`, because a developer who owns
a personal `system-design` skill would otherwise load that one without noticing.

We give up automatic discovery in clients that only scan `.github/`. AGENTS.md therefore tells every agent to
read the skill file explicitly.

## Consequences

- The `agent-assets` check validates every skill, every agent and the shared invariants of the entry files.
- Not verified: discovery by a real Copilot session. This needs the owner's editor.
- Rollback: copy the folders to `.github/` in the build of a release, never by hand.

## Revisit when

A client used by the project ignores `.claude/skills`, observed in a new conversation on a clean clone.
