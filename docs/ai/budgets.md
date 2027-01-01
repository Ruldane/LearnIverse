# Budgets and receipts

Decisions: [ADR 0038](../adr/0038-a-call-is-written-before-it-is-sent.md) and [ADR 0042](../adr/0042-a-ceiling-is-in-money.md).
Code: `ai/gateway/budgets.py`, `ai/gateway/prices.py`, and `ops.open_call` and `ops.close_call` in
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
| `family_budget_spent` | The family would pass its ceiling for 24 hours |
| `budget_spent` | All families together would |
| `order_changed` | The same step asked something else, for example after a correction of the page that it reads |
| `access_ended` | The person lost access, or another worker has the job |

## What is kept

- `ops.model_calls`: purpose, prompt, provider, model, outcome, tokens, cost, and the family. No person, no child, no word. 90 days. When the family is
  erased, the line stays without its name.
- `ops.model_steps`: a digest of the order, and the answer until the job ends. An answer can speak of a child, so no role reads it: only the
  worker that holds the job gets it, through the function.

## Look at what was spent

```bash
docker compose exec postgres psql --dbname learniverse --command "SELECT purpose, model, outcome, count(*), sum(tokens) AS tokens, round(sum(cost) / 1000000.0, 4) AS dollars FROM ops.model_calls WHERE created_at > now() - interval '24 hours' GROUP BY 1, 2, 3 ORDER BY 1, 2, 3"
```

An `unknown` counts at the most that it could cost, about three times the real figure in French. Many of them mean that the provider or the
gateway does not answer.

## Prices

An amount is a whole number of millionths of a dollar: 1,000,000 is one dollar. The table is `PRICES` in `ai/gateway/prices.py`.

- Before the answer, a call counts at the most that it could cost with the dearest model of the table.
- After it, at the price of the model that answered. A model without a price stays at the most.
- It is an estimate. The bill is at the provider, and so is the last ceiling: set one there too.

To add a model or change a price: open the page of prices of the provider, change the table and the day above it, then the test that holds the figures.
A region, a cache or a fast mode costs more: the table has to say it before an order asks for one.

## The two ceilings

In `.env`, in whole cents of a dollar, for the last 24 hours:

| Setting | Usual | What it stops |
|---|---|---|
| `AI_CENTS_A_DAY_FOR_A_FAMILY` | 30 | One family |
| `AI_CENTS_A_DAY_FOR_ALL` | 100 | All families together |

Before the answer, a lesson counts 8 cents at most, and 8 more if it is repaired. So one always fits while the family has spent less than 13. 0 stops all spending, and also the
invented provider, because a call is counted before anybody knows who answers.

After a change: `docker compose up --detach --wait worker`. What is not a whole number, or more than 99999, stops the worker, and its log says which
setting. When a line is not in `.env`, the usual value is taken.
