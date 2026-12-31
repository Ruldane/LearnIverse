# Resume on a new computer

You need Git and Docker with Compose v2. Nothing else, and no provider key.

```bash
git clone <repository-url> learniverse
cd learniverse
git status --short --branch
docker compose version
docker compose -f infra/compose/bootstrap.yaml run --rm bootstrap init
docker compose build checks
docker compose run --rm checks all
docker compose run --rm --build backend-checks
docker compose up --detach --wait --build api
```

`bootstrap init` creates `.env` and the local passwords in `.secrets/`. Run it as often as you want: it never changes an
existing value. On Linux with a user id other than 1000, export `LOCAL_UID` and `LOCAL_GID` first.

Expected result: every check prints `ok` and `checks` ends with `all checks passed`. `backend-checks` reports its tests as
passed. `api` is reported `Healthy`. It publishes no port, so there is nothing to open yet. `docker compose stop` stops it.
The build needs Internet access once. The checks run without network.

Then read, in this order: `AGENTS.md`, `docs/status.md`, the handoff of the active lot, and the current ticket.

## What a clone does not contain

- The original `LEARNIVERSE_MASTER_PLAN.md`. The versioned cards in `references/blueprint/v1/` replace it.
- Any key, document, database volume or model weight.
- A usable application. The `model-init`, `doctor` and `seed-demo` commands of blueprint card
  [s19](../../references/blueprint/v1/s19.md) are targets of later tickets. They do not exist yet.

## Known problems

| Symptom | Cause | Action |
|---|---|---|
| `all predefined address pools have been fully subnetted` | Too many Docker networks on this machine | `docker network ls`, then remove the unused networks of projects you own. The checks need no network |
| `dubious ownership` from Git inside a container | Another image than `checks` mounts the repository | Use the `checks` service, which declares the mount as safe |
