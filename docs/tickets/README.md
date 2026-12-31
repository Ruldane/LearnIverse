# Tickets

One ticket is one observable result and one reviewable diff. Lots T00 to T24 and their dependencies are in
[roadmap.md](roadmap.md). Finished and current tickets have a sheet in `docs/tickets/<lot>/`.

## Template

```markdown
# T13-b: Respect the math brief without affecting language level

Owner: learner-context
Depends on: T13-a
Read: docs/ai/context.md, blueprint s21a
Skills read: path, and the decision it led to
In scope:
Out of scope:
Acceptance:
- observable result
Checks:
Rollback:
Evidence: command, outcome, limitations
```

A ticket is done when every acceptance line has evidence that someone else can replay. If one line has no
evidence, the ticket is "in progress" or it is split.
