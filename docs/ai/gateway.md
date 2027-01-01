# The gateway

The only process that talks to an AI provider. The usual one is invented: no key, no cost, no Internet. A real one: [providers](providers.md).
Decisions: [ADR 0037](../adr/0037-one-process-asks-a-provider.md) and [ADR 0041](../adr/0041-the-key-comes-with-a-second-file.md).

Try it. It prints `fixture/1, ready: 0 + 0 tokens`:

```bash
docker compose run --rm --build probe
```

The gateway starts with the application. The worker asks it for [a lesson](lesson-drafts.md#keep-a-draft). Nothing else waits for it: when it is stopped,
a lesson fails with `unavailable` and the rest works.

## What is sent, and what is not

| Field of an order | What it is |
|---|---|
| `request_id` | A number made for this call. It is in the log of both sides |
| `purpose` | A line of the table `PURPOSES`, with its ceilings and its time. Anything else is refused |
| `prompt` | The name and the version of a prompt |
| `instructions` | Written by us. Never a text that was read somewhere |
| `material` | What was read, each piece with a handle such as `ev_1`. It is data, whatever it says |
| `answer_schema` | The shape of the answer, made from the class that will check it |
| `most_output_tokens` | A ceiling, never above the one of the purpose |
| `only_for` | Empty, or the one provider to whom a family agreed. Another one refuses the order, `another_recipient`, and sends nothing |

Who asks proves it with the secret of `.secrets/gateway_token`, made by `bootstrap init`. Without it, the order is not read.

A job never calls the gateway alone: it goes through the [receipt and the ceilings](budgets.md).

There is no field to choose a provider, and none for a model, an address, a tool, a name, a child, a family or a file name. Adding one breaks a test.
Who writes an order must still keep such words out of `instructions` and `material`: the gateway cannot recognise them.

The log has the purpose, the prompt, the model, the outcome, the tokens and the `request_id`. It has no word of an order or of an answer.

## What comes back

| Outcome | What is known | What who asks may do |
|---|---|---|
| `ok` | The provider finished | Use it after the check of its shape |
| `Misshapen` | Made by who asks: the shape is wrong. Says where, not what | One repair, in the same budget |
| `refused` | The provider will not answer | Say it. Never ask another provider instead |
| `incomplete` | It stopped before a whole answer, most often at the ceiling | Throw it away. A smaller order may work |
| `unavailable` | Nothing was done, nothing is paid. `not_allowed` and `not_accepted` last until [somebody looks](providers.md) | Try later |
| `unknown` | It may have been received, and paid | Nothing by itself. Somebody decides |

An order that is not allowed is not an outcome: it raises `OrderRefused`, because it is a defect of our code.

Who asks waits 150 seconds, more than any purpose. A new purpose with a longer time breaks a test.

## Add a provider

A class with `name`, `model` and `ask`, in `adapters/providers`. It asks once. It returns an outcome when it knows what happened, and lets any
other error go: the gateway then says `unknown`. Its library must not try again by itself. It raises `OrderRefused`, before anything
is sent, for an order that it cannot write. Then a name in `entrypoints/gateway.py`.
