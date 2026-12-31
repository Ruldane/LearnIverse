# Learniverse

An international AI tutor. A family photographs a worksheet, a child works with a teacher they chose,
the teacher separates reading difficulty from math level, proposes an activity, watches the answer and adapts.
A teacher can inspect every objective, its source and its answer key, then publish a version to a class.
An adult can use the same product without any school.

## State of the project

Foundations only. No application code exists yet: there is nothing to open in a browser.
[docs/status.md](docs/status.md) is the only place that says what works, with its evidence.

## Requirements

Git and Docker with Compose v2. Python and Node are not needed on the host.

## Commands available today

```bash
docker compose -f infra/compose/bootstrap.yaml run --rm bootstrap init
docker compose build checks
docker compose run --rm checks all
```

`bootstrap init` creates the missing local settings and passwords, and never changes an existing one.
`checks` has no network access and reads the repository in read-only mode.
Run `docker compose run --rm checks --help` for the list of individual checks.

## Where to go next

| You want to | Open |
|---|---|
| Contribute, as a human or an agent | [AGENTS.md](AGENTS.md) and [CONTRIBUTING.md](CONTRIBUTING.md) |
| Find a document | [docs/INDEX.md](docs/INDEX.md) |
| Resume work on a new computer | [docs/runbooks/fresh-clone.md](docs/runbooks/fresh-clone.md) |
| Understand the design | [docs/architecture/context.md](docs/architecture/context.md) |
| Report a vulnerability | [SECURITY.md](SECURITY.md) |
