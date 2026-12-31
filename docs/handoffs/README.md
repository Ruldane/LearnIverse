# Handoffs

One file per lot, `T00.md`, updated at the end or at the interruption of a session. The latest one that matches
the active ticket is enough to resume. Never paste a conversation or a secret here.

## Template

```markdown
# Handoff: ticket id

Base commit and branch:
Behavior implemented:
Decision and relevant ADR:
Files changed and owning module:
Contracts touched and compatibility:
Verified commands with outcomes:
Unverified checks and exact reason:
Data migration and rollback:
Known risk or open dependency:
Next failing test:
Next three files to open:
```

"Base commit" is the last commit before the handoff was written. It cannot name its own commit.
