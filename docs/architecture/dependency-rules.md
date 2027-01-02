# Dependency rules

Enforced by the `boundaries` check ([quality/checks.md](../quality/checks.md)) on
`apps/backend/src/learniverse`. The table and `scripts/checks/boundaries/rules.py` change together.
The React rules are at the end of this page.

| Layer | May import from the package | Libraries |
|---|---|---|
| `kernel` | `kernel` | Standard library only |
| `modules/<m>/domain` | `kernel`, own `domain` | Standard library only |
| `modules/<m>/ports` | The above, own `ports` | Pydantic |
| `modules/<m>/application` | The above, own `application`, `public.py` of another module | Pydantic |
| `modules/<m>/public.py` | `kernel`, own `domain`, `ports`, `application` | Pydantic |
| `modules/<m>/actions` | `kernel`, shared `actions`, own `domain`, `ports`, `application`, `actions`, `public.py` of another module | Pydantic |
| `modules/<m>/adapters` | `kernel`, own `domain`, `ports`, `application`, `adapters` | Any |
| `actions` | `kernel`, `actions` | Pydantic |
| `ai` | `kernel`, `actions`, `ai`, `public.py` of a module | Pydantic |
| `adapters` | `kernel`, `adapters`, `ai`, `public.py` of a module | Any |
| `transports` | `kernel`, `actions`, `transports`, `public.py` of a module | Any |
| `bootstrap`, `entrypoints` | Everything. They assemble the implementations | Any |

Rules that hold everywhere, assembly included:

1. `anthropic` and `openai` are imported only under `adapters/providers`. `deepagents` is imported only under
   `adapters/deepagents`.
2. No import cycle between two files, including through a third one.
3. Catch-all file names (`utils.py`, `helpers.py`, `service.py`, `models.py`, `all_agents.py`) are refused.
4. A file outside these layers is refused. A new layer needs an ADR.

`apps/extractor`, `apps/encoder`, `apps/fetcher`, `apps/listener` and `apps/speaker` are other processes, each with its own image and lockfile. They import nothing from the backend, and
the backend nothing from them: they speak over HTTP. The `boundaries` check does not read them.

## React application

Enforced by `web-checks` on `apps/web/src`. This table and `apps/web/.dependency-cruiser.mjs` change together.

| Layer | May import |
|---|---|
| `app` | Everything below |
| `routes` | `features/<f>/public.ts`, `design`, `shared`, `locales` |
| `features/<f>` | Itself, `public.ts` of another feature, `design`, `shared`, `locales` |
| `shared` | `shared`, `locales` |
| `design` | `design`, `shared`. It knows no business and holds no text |
| `locales` | Nothing |

`apps/web/renderer` is another process: it imports nothing from `src`, and prints the built page.
No cycle, and no provider SDK in the browser. One forbidden example per direction is kept in
`apps/web/tests/boundaries/forbidden/` and must stay refused.
