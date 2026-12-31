# Learniverse contributor contract

Learniverse is an international AI tutor for families, adults and teachers.
This file is the single authority for every coding agent and every human.
Conversation history is never a source of truth. The repository is.

## Reading path

1. [docs/INDEX.md](docs/INDEX.md): where each question is answered.
2. [docs/status.md](docs/status.md): what is done, what is next.
3. The current ticket under [docs/tickets/](docs/tickets/README.md).
4. Only the blueprint cards that the ticket names, under `references/blueprint/v1/`.

## Working rules

1. Check `git status` and scoped instructions. Preserve edits you do not own.
2. Identify the owning module, its public contract, its tests and its reference card.
3. Read the matching skill in `.claude/skills/` explicitly, even when the client did not load it.
   Record in the ticket the path you read and the decision it led to.
4. For a boundary change, document the failure path, the migration and the rollback in an ADR.
5. Establish a failing behavior test first. Implement one independently reviewable slice.
6. Run the focused checks, then `docker compose run --rm checks all`. When `apps/backend` changed, add
   `docker compose run --rm --build backend-checks` and the [integration tests](docs/quality/checks.md#backend).
   When `apps/web` changed, add `web-checks` the same way, then the [browser tests](docs/quality/checks.md#web).
7. Update status, ADRs, reference dates and the handoff in the same slice.
8. Report evidence, skipped checks, risks and the next narrow action.

## Invariants

- Maintained files stay at or below 400 physical lines. Aim for 100 to 200. A warning starts above 300.
- One responsibility per module. Other modules are reached through `public.py` or a typed port only.
- Every AI action goes through the common catalog, and every catalog action the tutor can call is an MCP tool.
- Provider keys are readable by the `gateway` process only. Secrets never enter Git, logs, prompts or images.
- Access rights are checked before search ranking, before a prompt is built and before a result is published.
- Fixtures are synthetic. Real learner uploads, conversations and credentials are never test data.
- A skipped or unexecuted check is reported as skipped, never as passed.
- Destructive data resets such as `docker compose down -v` are never a shortcut.

## Languages

- Code, comments, tests, commits and technical documentation: English.
- Interfaces and learning content: translated through locale files, never hardcoded.
- Replies to the project owner: French.

## Ask the owner first

A consequential product decision, a destructive operation, a new paid service, a major
architectural change, or anything that would expose real learner data. Decide the rest and record it.

## Fresh clone

Follow [docs/runbooks/fresh-clone.md](docs/runbooks/fresh-clone.md).
The deterministic demo never requires a provider key.
