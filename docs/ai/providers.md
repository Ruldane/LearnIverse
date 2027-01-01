# Providers

Who can answer behind [the gateway](gateway.md). Decision: [ADR 0039](../adr/0039-the-habits-of-a-library-are-turned-off.md).

| Name | State | Code |
|---|---|---|
| `fixture` | The only one that can be started. Invented, free | `adapters/providers/fixture.py` |
| `anthropic` | Written and tested against a false network. No key reaches it before T11-e | `adapters/providers/anthropic.py` |
| `openai` | T11-d | |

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

### When it says `not_allowed` or `not_accepted`

The log of the gateway has one line, such as `anthropic: 400 invalid_request_error, req_...`. It never has the message, which can repeat words of the
order. The number that starts with `req_` finds the request in the console of Anthropic.

- `not_allowed`: the key, the payment, the name of the model, or the monthly limit of the account.
- `not_accepted`: first look at the spending limit that you set at Anthropic, because reaching it gives this answer too. Then at the shape of
  the answer: no recursion, and a list of `minItems` 0 or 1.

### Before a real text about a child

Claude Opus 5.6 keeps what it receives for 30 days and cannot be used without that. Claude Sonnet 5.6 has no such condition. The names of the
fields of a shape are kept up to 24 hours apart from the rest: never put a name or a fact about somebody in a shape.
