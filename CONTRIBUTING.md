# Contributing

[AGENTS.md](AGENTS.md) holds the rules. This page describes the life of one change.

## One slice

1. Take the "next eligible ticket" of [docs/status.md](docs/status.md). If it has no sheet,
   write one from the [ticket template](docs/tickets/README.md).
2. Write a test that fails for the expected reason. Keep the failing output for the ticket.
3. Implement the smallest change that makes it pass.
4. Run `docker compose run --rm checks all`. Add `docker compose run --rm --build backend-checks` and
   the [integration tests](docs/quality/checks.md#backend) for the backend, `web-checks` and the [browser tests](docs/quality/checks.md#web) for the web application.
5. Read your own diff: `git diff --stat`, then `git diff --check`.
6. Update the ticket evidence, `docs/status.md` and, at the end of a session, the handoff.
7. Commit with the ticket id: `T03-b: expose profile_get over MCP`.

## Size of a change

Aim for 50 to 250 lines of logic. Above 350 manual lines, split the change or explain in the ticket why
it cannot be split. A visual improvement, a provider change and a migration are three changes.

Split a file by responsibility and name the parts after what they do. `part1.py`, `utils.py`,
`helpers.ts`, `service.py` and `models.py` as catch-all files are refused in review.

## Decisions

Record a decision in `docs/adr/` when it touches a boundary, a critical contract, storage, security or a
provider. Start from the [ADR template](docs/adr/0000-template.md).

## Automated fixes

`docker compose run --rm --entrypoint ruff tools format scripts` rewrites Python formatting.
`tools` is the only tooling service allowed to write in the working tree.
