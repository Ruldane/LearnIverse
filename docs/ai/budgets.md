# Budgets and receipts

Decision: [ADR 0038](../adr/0038-a-call-is-written-before-it-is-sent.md). Code: `ai/gateway/budgets.py`, and `ops.open_call` and `ops.close_call` in
PostgreSQL.

A job that needs a model asks through `Accounts`, never through the gateway alone:

```python
told = await asking(accounts.step(job, "plan"), order, Plan)
```

`plan` is the name of a step. One step of one job sends one order, whatever the number of attempts. A repair has its own name, such as
`plan_repair`.

| When the worker stops | What is written | What the next attempt does |
|---|---|---|
| Before the receipt | Nothing | Sends the order |
| After the receipt, before the answer | `unknown`, at its most | Is told `unknown`. Sends nothing |
| After the answer | The outcome, its tokens, the answer | Gets the same answer. Pays nothing |
| The gateway said `unavailable` | `unavailable`, 0 token | Sends the order again, as a new call |

The job ends with one of these codes, and nothing is sent:

| Code | Why |
|---|---|
| `family_tokens_spent` | The family would pass its ceiling for 24 hours |
| `tokens_spent` | All families together would |
| `order_changed` | The same step asked something else, for example after a correction of the page that it reads |
| `access_ended` | The person lost access, or another worker has the job |

## What is kept

- `ops.model_calls`: purpose, prompt, provider, model, outcome, tokens, and the family. No person, no child, no word. 90 days. When the family is
  erased, the line stays without its name.
- `ops.model_steps`: a digest of the order, and the answer until the job ends. An answer can speak of a child, so no role reads it: only the
  worker that holds the job gets it, through the function.

## Look at what was spent

```bash
docker compose exec postgres psql --dbname learniverse --command "SELECT purpose, model, outcome, count(*), sum(tokens) AS tokens FROM ops.model_calls WHERE created_at > now() - interval '24 hours' GROUP BY 1, 2, 3 ORDER BY 1, 2, 3"
```

An `unknown` counts at the most that it could cost, about three times the real figure in French. Many of them mean that the provider or the
gateway does not answer.

The two ceilings are given to `PostgresCalls`. Nothing sets them yet: the first job that asks a model will read them from `.env` (T12).
