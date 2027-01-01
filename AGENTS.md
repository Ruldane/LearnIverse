# Learniverse contributor contract

Learniverse is an international AI tutor for families, adults and teachers.
This file is the single authority for every coding agent and every human.
Conversation history is never a source of truth. The repository is.

## Someone just cloned this

They may not be a developer. Do the steps for them, say in plain words what each one does, and show what you saw.

1. Check `git --version`, `docker compose version` and `docker info`. Docker absent: they install it from <https://docs.docker.com/get-started/get-docker/>.
   Docker stopped: they open it. It needs about 10 GB of disk and 4 GB of memory. Nothing else: no Python, no Node, no key.
2. `docker compose ls`: when `learniverse` is there already, another copy runs on this computer. Ask first: a second one would take its place and its data.
3. Create the local settings and passwords, then start. The first build takes long and needs Internet access.
   When another program holds port 8080, write a free one in `EDGE_PORT` of `.env` between the two commands.

   ```bash
   docker compose -f infra/compose/bootstrap.yaml run --rm bootstrap init
   docker compose up --detach --wait --build
   ```

4. Open `http://127.0.0.1:` followed by the `EDGE_PORT` of `.env`, and check that the first answer is "Yes, it answers."
5. Help them [sign in with a fictional account](docs/data/identity.md#sign-in-with-a-fictional-account). They copy the password themselves. Never print it.
6. Ask what they want to do, and take the row.

| They want to | Open |
|---|---|
| Try it: what works, what does not | [README](README.md#what-works-today) |
| Repair a start that fails | [Known problems](docs/runbooks/fresh-clone.md#known-problems) |
| Run every check | [Fresh clone](docs/runbooks/fresh-clone.md) |
| Change or add something | The reading path below, then the working rules |
| Stop, and keep the data | `docker compose stop` |
| Update to a newer version | `git pull`, then step 3 again. Both commands keep what exists |

These are optional. Each one needs something that only they can give, so explain it and wait for their yes:

| Option | Needs | Open |
|---|---|---|
| A real AI model, that writes lessons for an adult to read. Tried once, with an invented child | A provider key, and each call is paid | [Providers](docs/ai/providers.md) |
| An e-mail when a child asks for help | A mail account | [Alert mail](docs/runbooks/alert-mail.md) |
| Their own AI application, over MCP | A client that speaks HTTP | [Connect](docs/mcp/connect.md) |

Before real people use it, say what is missing: [risks](docs/architecture/risks.md). Until then, invented people only.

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
- Replies to the project owner: French. To anybody else: the language they write in.

## Ask the owner first

A consequential product decision, a destructive operation, a new paid service, a major
architectural change, or anything that would expose real learner data. Decide the rest and record it.
