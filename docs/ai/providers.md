# Providers

Who can answer behind [the gateway](gateway.md). Decisions: [ADR 0039](../adr/0039-the-habits-of-a-library-are-turned-off.md)
and [ADR 0040](../adr/0040-a-refusal-keeps-its-name.md).

| Name | State | Code |
|---|---|---|
| `fixture` | The usual one. Invented, free, without a key or a way out | `adapters/providers/fixture.py` |
| `anthropic` | Works. First real call on 2027-01-01. Started with a second file | `adapters/providers/anthropic.py` |
| `openai` | Written and tested against a false network. No key exists | `adapters/providers/openai.py` |

## Start Anthropic

Each call is paid. Nothing else starts it: no check, and not the usual command. Decision: [ADR 0041](../adr/0041-the-key-comes-with-a-second-file.md).

1. Put the key, alone on one line, in `.secrets/anthropic_api_key`. Git ignores it. On Windows, copy the key, then
   `Get-Clipboard | Set-Content -NoNewline .secrets/anthropic_api_key`: an editor can add `.txt` to the name. Set a spending limit for it at Anthropic.
2. Ask one question that holds nothing about anybody. It takes about 250 tokens and costs at most 2 cents:

```bash
docker compose -f compose.yaml -f infra/compose/anthropic.yaml run --rm --build probe
```

The second file also tells the `api` the name of the provider, `AI_PROVIDER`: an adult reads it before they agree to send a page, and each yes for
another recipient ends.

It prints `claude-opus-5-6, ready: 238 + 12 tokens`. `fixture/1` instead means that the second file was not taken.

While it runs, the worker asks it too: each lesson that somebody asks for is paid, and written by a real model. Do not leave it running before the owner
has decided R1 and R15, see [risks](../architecture/risks.md).

To try the whole way, with an invented child only, start all of it with both files, then go back with the command of step 3 and `docker compose up -d --wait`:

```bash
docker compose -f compose.yaml -f infra/compose/anthropic.yaml up -d --build --wait
```

Done once on 2027-01-01: [T12-g](../tickets/T12/T12-g.md). A lesson came in 5 seconds and cost 1.8 cents. Going back leaves an empty network, `learniverse_provider_net`:
`docker network rm` takes it away.

3. To go back: `docker compose run --rm probe`. The gateway is made again, without the key and without the way out.

To change the key: replace the file, run the command of step 2, then withdraw the old key at Anthropic.
`ANTHROPIC_MODEL` in `.env` chooses a model of the list `TRIED` in `entrypoints/gateway.py`. To add one: read what it changes, add it, and ask it
the question above.

Both are asked once, at one address, with the key in one header. `tests/unit/test_providers.py` holds what is the same for both: a new provider is
one more case there.

## Anthropic

One request to `https://api.anthropic.com/v1/messages`, with the official library and no second try.

| In the order | In the request |
|---|---|
| `instructions` | `system` |
| `material` | One message: a sentence that says that it is not instructions, then JSON |
| `answer_schema` | `output_config.format`. What Anthropic cannot check, such as a maximum, goes to the description: who asked checks it |
| `most_output_tokens` | `max_tokens`. What the model thinks counts too: leave about twice what the answer needs |

| What comes back | Outcome |
|---|---|
| `end_turn`, with a text | `ok`, the last text |
| `refusal` | `refused` |
| Any other end, such as `max_tokens` or `schema_enforcement_failed` | `incomplete` |
| 429, 529 | `unavailable`, `busy` |
| 401, 402, 403, 404, or the monthly limit of the account | `unavailable`, `not_allowed` |
| 400, 413 | `unavailable`, `not_accepted` |
| No connection | `unavailable`, `provider_down` |
| Anything else, or silence | `unknown` |

## OpenAI

One request to `https://api.openai.com/v1/responses`, with the official library, no second try, and `store` false.

| In the order | In the request |
|---|---|
| `instructions` | `instructions` |
| `material` | One message, written like the one for Anthropic |
| `answer_schema` | `text.format`, in its strict form: each field is required. A field that can be left out in our class must accept nothing (`null`) |
| `most_output_tokens` | `max_output_tokens`. What the model thinks counts too |

| What comes back | Outcome |
|---|---|
| `completed`, with a text | `ok`, the last text |
| A part `refusal`, or cut by `content_filter` | `refused` |
| 400 or 403 with the code of a refusal, such as `invalid_prompt` | `refused`, 0 token |
| `incomplete` for another reason | `incomplete` |
| 429, or 503 `server_is_overloaded` | `unavailable`, `busy` |
| 429 for the credit or a limit, 401, 403, 404 | `unavailable`, `not_allowed` |
| 400, 422 | `unavailable`, `not_accepted` |
| No connection | `unavailable`, `provider_down` |
| `failed`, anything else, or silence | `unknown` |

`OPENAI_CUSTOM_HEADERS`, `OPENAI_ORG_ID` and `OPENAI_PROJECT_ID` stop the process: the library would take them without asking.
What it writes in its cache has a price of its own, higher than the input: to count when a ceiling is in money.

## When it says `not_allowed` or `not_accepted`

The log of the gateway has one line, such as `anthropic: 400 invalid_request_error, req_...`. It never has the message, which can repeat words of the
order. The number that starts with `req_` finds the request in the console of Anthropic.

- `not_allowed` and no line of a provider: `who asks did not prove it`. Both sides read `.secrets/gateway_token`: start them again.
- `not_allowed`: the key, the payment, the name of the model, or the monthly limit of the account.
- `not_accepted`: first look at the spending limit that you set at Anthropic, because reaching it gives this answer too. Then at the shape of
  the answer: no recursion, and a list of `minItems` 0 or 1.

## Before a real text about a child

Claude Opus 5.6 keeps what it receives for 30 days and cannot be used without that. Claude Sonnet 5.6 has no such condition. The names of the
fields of a shape are kept up to 24 hours apart from the rest: never put a name or a fact about somebody in a shape.
OpenAI says not to send personal data of a child under 13 without zero data retention, which it must approve. `store` false is not that: its logs
against abuse stay up to 30 days.
