# 0046: A draft belongs to the adults until one of them accepts it

- Date: 2027-01-01
- State: Accepted
- Ticket: [T12-d](../tickets/T12/T12-d.md)

## Context

A draft that code accepts can still say something false ([ADR 0043](0043-a-model-proposes-words-and-pairs-of-numbers.md)). It takes up to some minutes,
and it is paid. The worker has no right on a table ([ADR 0028](0028-a-document-is-opened-by-a-process-with-nothing-to-lose.md)).

## Options for what is kept

| | What the model wrote | The lesson that code made of it |
|---|---|---|
| Questions | Computed again at each reading | Written once |
| When code changes later | An accepted lesson can change, or be refused, in the middle of a path | It stays what the adult read |

## Decision

- **The lesson that code made is kept**, in `content.lesson_drafts`, with the model and the version of the rules. A source has its name, such as
  `fact:more-parts`: a handle means nothing after its order.
- **Only adults of the family read it.** PostgreSQL hides it from the session of a child. T12-e opens the accepted one, and only that one.
- **The choices of the adult are copied when they ask.** A change in the middle would make another order, and the first one is already paid.
- **One draft at a time for a child.** Asking twice by mistake costs nothing. Asking for another one needs a refusal, in T12-e.
- **A loop of its own in the worker.** A lesson can take five minutes, and a page should not wait behind it.
- **The gateway starts with the application**, with the invented provider. The real one still needs its second file
  ([ADR 0041](0041-the-key-comes-with-a-second-file.md)).
- **The two ceilings are settings, in cents for 24 hours**: 30 for a family, 100 for everybody. A lesson and its repair count 17 cents at most before
  the answer, and should cost about 4: an estimate, until T12-g. Zero stops all spending.

## Consequences

The worker now reads the secret that proves who asks the gateway. It still has no key and no way out to the Internet.
The process that opens the files of people has no part in this: it stays alone with the worker on its own network.
Failure path: the gateway away, three attempts in about half a minute, then `unavailable`. The written lesson is still there.

## Revisit when

A family wants several lessons at the same time, or the ceilings stop people who did nothing wrong.
