# Dependency rules

Enforced by the `boundaries` check ([quality/checks.md](../quality/checks.md)) on
`apps/backend/src/learniverse`. The table and `scripts/checks/boundaries/rules.py` change together.
The React rules arrive with T01-c.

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
