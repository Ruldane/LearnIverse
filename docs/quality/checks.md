# Repository checks

`docker compose run --rm checks <name>`. Code: `scripts/checks/`. Tests: `scripts/tests/`.
Design: [ADR 0004](../adr/0004-checks-container.md).

| Check | Refuses | Does not prove |
|---|---|---|
| `lines` | Text above 400 physical lines or 100,000 bytes, invalid UTF-8, symbolic links, unknown binaries. Warns above 300 lines | That a file has one responsibility |
| `links` | A relative link to a missing or untracked file, or to a missing heading | That external links work |
| `assets` | A skill or agent with a missing section, a wrong name, an unknown skill, or a write scope that contradicts its tools. An entry file that lost an invariant | That an agent obeys |
| `boundaries` | A forbidden import, a vendor SDK outside its adapter, an import cycle, a catch-all file name | Dynamic imports, React imports: see Web below |
| `format`, `lint` | Badly formatted or suspicious Python: tooling, backend, extractor, encoder, fetcher, speaker and listener | |
| `types` | Untyped tooling code | Types of the backend, the extractor, the encoder, the fetcher, the speaker and the listener: see below |
| `unit` | A regression of the checks themselves, a GitHub workflow that differs from the documents, a model file without its digest | That GitHub ran it: see the page Actions |
| `all` | Any of the above | That the application works |

Eight files written by a package manager are exempt from `lines`, by exact path, in `scripts/checks/file_size.py`:
`pnpm-lock.yaml`, `apps/backend/uv.lock`, `apps/encoder/uv.lock`, `apps/extractor/uv.lock`, `apps/fetcher/uv.lock`, `apps/listener/uv.lock`, `apps/speaker/uv.lock`
and `infra/checks/requirements.txt`.
A folder is never exempt.

`nothing to check yet` means that the check ran on zero files. It is not a proof.

## Backend

`docker compose run --rm --build backend-checks` runs the types and tests of `apps/backend`, offline, with the locked
dependencies. It also compares each action with its recorded contract in `contracts/actions/`. Keep `--build`: the image
holds a copy of the code, so without it an old copy is tested.

```bash
docker compose -f infra/compose/integration.yaml up --build --exit-code-from integration
docker compose -f infra/compose/integration.yaml down
```

`integration` tests roles, migrations, readiness and sign-in on a real PostgreSQL, prepared by the same
`infra/db/roles.sql` as the application. There, the sign-in service is a fake that signs real tokens and can lie. The real
Keycloak is tested by `e2e`. This database lives in memory, has no network and synthetic passwords. It never touches the data of the
application. It runs `roles.sql` twice, because an operator can do so.

## Gateway

```bash
docker compose run --rm --build probe
```

`probe` asks the real [gateway](../ai/gateway.md), over its network, and prints `fixture/1, ready: 0 + 0 tokens`. The provider is invented: no key and no cost.

## Extractor

`docker compose run --rm --build extractor-checks` runs the types and tests of `apps/extractor`, offline. They send invented pages to the
real server, which opens them with the real Poppler and Tesseract. About one minute.

## Fetcher

`docker compose run --rm --build fetcher-checks` runs the types and tests of `apps/fetcher`, offline, on an invented web with real connections and
real certificates. Less than one minute. To try a real address: [open an address](../data/addresses.md).

## Encoder

`docker compose run --rm --build encoder-checks` runs the types and tests of `apps/encoder`, offline, with the real model. Then it prints, for
each language, how many of 24 invented pages are found by other words. Less than one minute, after a first build that takes 330 MB from
huggingface.co. To change the model: [ADR 0034](../adr/0034-a-local-model-chosen-by-measure.md), then `infra/models.lock.json`, the
`Dockerfile`, `SPACE` in `model.py` and `tests/known.json` together.

## Speaker

`docker compose run --rm --build speaker-checks` runs the types and tests of `apps/speaker`, offline, with the real voices, and with a false program that breaks when
it is told to. Less than one minute, after a first build that takes 130 MB from huggingface.co. To change a voice: [ADR 0070](../adr/0070-a-voice-of-our-own-chosen-by-measure.md), then
`infra/models.lock.json`, the `Dockerfile` and the credits of [voices](../runbooks/voices.md#the-voices-of-learniverse) together. No check can say that a voice is pleasant: a person listens.

## Listener

`docker compose run --rm --build listener-checks` runs the types and tests of `apps/listener`, offline, with the real models and thirteen sentences that our own voices
said. Less than one minute, after a first build that takes 83 MB from huggingface.co. To add a way to say an answer: `words.py`, then a test. To add a conversation to the
studio: the same place in `en.json` and `fr.json` of `modules/labs/content/`, its name in `SceneId`, then `test_scenes.py` and the journey `studio.spec.ts`, which asks the
real model if it knows every word of every line. A word that it does not know is refused: say it in another way. To change a model: [ADR
0072](../adr/0072-what-a-child-says-becomes-one-of-four-answers.md), then `infra/models.lock.json` and the `Dockerfile` together. No check proves that a real child is
understood: nobody was recorded.

## Search

```bash
docker compose -f infra/compose/evaluation.yaml up --build --exit-code-from evaluation
docker compose -f infra/compose/evaluation.yaml down
```

`evaluation` asks 308 questions to the real API, with the real worker, database and model, on invented pages and without network. It stops
when a language finds fewer pages than recorded, or when one page of another child is in an answer. It also counts what the two readers of danger find in
170 invented sentences ([ADR 0074](../adr/0074-what-a-child-writes-is-read-for-danger-first.md)). Less than one minute after the build.
Run it when the search, the encoder, the questions or the signs of danger change. What the figures say: [evaluation](../ai/evaluation.md).

## Web

```bash
docker compose run --rm --build web-checks
docker compose up --detach --wait --build
docker compose run --rm --build e2e --grep @up
docker compose stop api
docker compose run --rm e2e --grep @down
docker compose start api
docker compose stop identity
docker compose run --rm e2e --grep @identity-down
docker compose start identity
```

`web-checks` runs formatting, lint, types, import rules and component tests, offline. `e2e` opens the real page in Chromium
through the proxy. It plays the role of the `smoke` check of the blueprint. It signs in with the fictional
accounts, at the address of `PUBLIC_URL`. Always choose one group: `@up`, `@down` (API stopped) or `@identity-down`.
A file of tests that sends pages goes in `SEND_FILES` of `apps/web/playwright.config.ts`. They share one account, and the server takes one file at a
time from one person: run together, they fail now and then on a slow machine.

Pictures of reference are in `apps/web/tests/e2e/references/`. A sheet that differs from them is refused. To change them:
[worksheet](../design/worksheet.md#change-the-pictures-of-reference).

The `mcp-parity` check of the blueprint is `test_parity.py`, part of `integration`: the official Python client and the page ask
the same questions on the same tables. `mcp.spec.ts`, part of `e2e`, signs in for real with the official TypeScript client.

## On GitHub

Every push and every pull request runs the commands of the [runbook](../runbooks/fresh-clone.md) and of this page on new
machines, in ten groups side by side: `.github/workflows/checks.yml`. A group that fails does not hide the others. Docker
Compose is older there (2.38.2): a service takes from one file only, never from a file that takes from another. No
check exists only there: the check `unit` refuses a command that the documents do not have, and the opposite. It also
refuses an action without its commit, a right to write, and a secret.

When the application does not start, its last messages are shown, as on your computer:

```bash
docker compose logs --tail 200
```

## Change a version

```bash
docker run --rm -v ./infra/checks:/w -w /w ghcr.io/astral-sh/uv:0.13.7-python3.13-trixie-slim uv pip compile --upgrade --generate-hashes --python-version 3.13 --universal requirements.in -o requirements.txt
docker compose build checks
docker compose run --rm checks all
```

For the backend, edit `apps/backend/pyproject.toml`, then rebuild its lockfile. The same in `apps/extractor`, `apps/encoder`, `apps/fetcher`, `apps/listener` and `apps/speaker`:

```bash
docker run --rm -v ./apps/backend:/app -w /app ghcr.io/astral-sh/uv:0.13.7-python3.13-trixie-slim uv lock
```
