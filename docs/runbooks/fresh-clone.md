# Resume on a new computer

You need Git and Docker with Compose v2. Nothing else, and no provider key.

```bash
git clone https://github.com/Ruldane/LearnIverse.git learniverse
cd learniverse
git status --short --branch
docker compose version
docker compose -f infra/compose/bootstrap.yaml run --rm bootstrap init
docker compose build checks
docker compose run --rm checks all
docker compose run --rm --build backend-checks
docker compose run --rm --build extractor-checks
docker compose run --rm --build fetcher-checks
docker compose run --rm --build encoder-checks
docker compose run --rm --build speaker-checks
docker compose run --rm --build listener-checks
docker compose run --rm --build web-checks
docker compose -f infra/compose/integration.yaml up --build --exit-code-from integration
docker compose -f infra/compose/integration.yaml down
docker compose up --detach --wait --build
```

`bootstrap init` creates `.env` and the local passwords in `.secrets/`. Run it as often as you want: it never changes an
existing value. On Linux with a user id other than 1000, export `LOCAL_UID` and `LOCAL_GID` first.

Expected result: every check prints `ok` and `checks` ends with `all checks passed`. `backend-checks`, `extractor-checks`,
`fetcher-checks`, `encoder-checks`, `speaker-checks`, `listener-checks` and `web-checks` report their tests as passed. `integration`
ends with code 0. `postgres`, `identity`, `edge`, `web`, `renderer`, `extractor`, `fetcher`, `encoder`, `speaker`, `listener`, `gateway`, `worker`, `api` and `mcp` are reported `Healthy`, and `migrate` as `Exited`: its work is done. <http://127.0.0.1:8080> shows a
page whose first answer is "Yes, it answers." To sign in: [identity](../data/identity.md#sign-in-with-a-fictional-account). `docker compose stop` stops the application.
The build needs Internet access once, also to take the files of a local model (330 MB), of two voices (130 MB) and of two models that listen (83 MB). The checks run without network.

To only start and try it, the two commands with `bootstrap init` and `docker compose up` are enough. An AI agent follows
[AGENTS.md](../../AGENTS.md#someone-just-cloned-this). To work on it, read in this order: `AGENTS.md`, `docs/status.md`, the handoff of the active lot, and the current ticket.

## What a clone does not contain

- The original `LEARNIVERSE_MASTER_PLAN.md`. The versioned cards in `references/blueprint/v1/` replace it.
- Any key, document, database volume or model weight. The images of the encoder, the speaker and the listener take theirs when they are built.
- A finished application: [what works today](../../README.md#what-works-today). The `model-init`, `doctor` and `seed-demo` commands of blueprint card
  [s19](../../references/blueprint/v1/s19.md) are targets of later tickets. They do not exist yet.

## Known problems

| Symptom | Cause | Action |
|---|---|---|
| `port is already allocated` or `address already in use` | Another program holds 8080 | Set `EDGE_PORT` in `.env`, for example 8088, then start again |
| The data of another copy appears, or its containers are made again | Two clones on one computer have the same name, `learniverse` | Keep one. Or give the second one another `COMPOSE_PROJECT_NAME`, `EDGE_PORT` and other ranges in `.env`, before its first start |
| `Pool overlaps with other one on this address space` | Another network uses the declared range | Set `APP_SUBNET`, `RENDER_SUBNET`, `READ_SUBNET`, `MEANING_SUBNET`, `VOICE_SUBNET`, `GATEWAY_SUBNET`, `MAIL_SUBNET`, `MAIL_OUT_SUBNET`, `DATA_SUBNET` and `EDGE_SUBNET` in `.env` |
| `bind source path does not exist` with a name in `.secrets` | A newer version needs a new password | Run `bootstrap init` again. It keeps the existing ones |
| `identity` stays unhealthy, `docker compose logs identity` ends before `realm learniverse applied` | The administrator password in `.secrets/` is not the one of the first start | [Change a secret](../data/identity.md#change-a-secret) |
| Signing in answers `Invalid parameter: redirect_uri` | `PUBLIC_URL` changed and `identity` kept running | `docker compose up --detach --wait` |
| `migrate` fails with `The role learniverse_worker does not exist` | The database is older than this version | [Add the role](../data/database.md#after-an-update-that-adds-a-role). Nothing was changed |
| `migrate` fails with `password authentication failed` | `.secrets/` was created again, the database kept the old passwords | [Apply the new ones](../data/database.md#repair-a-role-or-change-a-password). Never delete the volume for this |
| `all predefined address pools have been fully subnetted` | Too many Docker networks on this machine | `docker network ls`, then remove the unused networks of projects you own. The checks need no network, and the application declares its own ranges |
| `encoder` restarts again and again | Docker has less than 1.5 GB left for it | Give Docker more memory, or `docker compose stop encoder`: pages are then found by their words only |
| "This voice does not work right now" on a lesson | The container `speaker` is stopped, busy or short of memory | [Voices](voices.md#the-page-says-that-the-voice-does-not-work) |
| "This does not work right now. Your answer was not given" on a lesson | The container `listener` is stopped, busy or short of memory | [Voices](voices.md#the-page-does-not-understand-what-a-child-says) |
| `worker` restarts again and again, its log names `AI_CENTS_...` | A ceiling in `.env` is not a whole number | [The two ceilings](../ai/budgets.md#the-two-ceilings) |
| `dubious ownership` from Git inside a container | Another image than `checks` mounts the repository | Use the `checks` service, which declares the mount as safe |
