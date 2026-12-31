# Claude Code entry point

@AGENTS.md

## Specific to Claude Code

- Project agents live in `.claude/agents/`, project skills in `.claude/skills/`.
- A personal skill with the same name hides a project skill. Project skills therefore use
  distinct names. See [ADR 0002](docs/adr/0002-agent-asset-locations.md).
- The main session is the coordinator. It splits, orders, verifies and integrates.
  Give a specialist a mission sheet, never the whole conversation.
  See [docs/architecture/delegation.md](docs/architecture/delegation.md).
- At most two agents write at the same time, each in its own worktree and write scope.
