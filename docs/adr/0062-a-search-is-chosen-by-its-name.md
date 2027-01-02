# 0062: A search is chosen by its name among our own, and nobody writes one

- Date: 2027-01-02
- State: Accepted
- Ticket: [T14-f](../tickets/T14/T14-f.md)

## Context

An adult wants a page about what their child learns, and has no address. The plan asks that a search holds concepts only: no name, no school, no line of
a page (blueprint s10, step 3). A search engine keeps what it receives, and nothing can take it back.

## Options

1. A field where the adult writes, and a filter that takes out names. Free, and no filter knows each nickname, each school or each sentence about a child.
2. A model that turns a wish into a search. It reads the wish first, so the words leave anyway, for a provider.
3. Questions that the server makes from lists of the repository. The page sends the name of one. Less free, and what leaves is known in advance.

And for the door: one that is open for addresses could let searches leave too, or searches could be another choice.

## Decision

- **Option 3.** A question is a skill, a kind of page (an explanation, exercises, a game) and, if the adult wants, a class. The words are in
  [words.json](../../apps/backend/src/learniverse/modules/ingest/content/words.json) and the classes are those of [ADR
0032](0032-a-child-follows-a-grade-from-a-closed-list.md).
  A class is searched in the language of its school. The route takes a name, and has no place for words.
- **The adult reads the exact words before they leave.** The class of the child is never filled in for them: it is theirs to say.
- **A third state of the door, `searched`.** It lets addresses and searches leave. It is allowed and stopped apart, and the list says who and when.
- **What comes back is a candidate.** At most ten, each on one short line, without a link, and only with an address that we would open. Nobody opened them.
  One becomes a document only when an adult brings it, by the path of [ADR 0058](0058-the-door-of-a-family-is-closed-until-an-adult-opens-it.md).
- **20 a day for a family, counted before the search leaves.** An answer that got lost may have been paid. Only the time is kept: neither what was asked nor what was found.
- **The engine is invented.** A real one has a price, a key and terms: the owner chooses it. Another name in `SEARCH_ENGINE` stops the API.
- **No child, no assistant and no teacher can search.** There is no action for it in the catalog.

## Consequences

- There is one skill today, so 66 questions. Each new skill adds its words in two languages, and a list with a hole stops the process.
- A family cannot search for something else than what we teach. They have a browser for that, and can give the address.
- With a real engine, the words say that somebody looks for a class and a subject, from the address of this installation. Not who.
- The API has no way out. A real engine needs its own process, with its key and its network, like the [gateway](0041-the-key-comes-with-a-second-file.md).
- The page of the invented engine says that it is invented, and its addresses end with `.invalid`, which leads nowhere.

## Rollback

Go back to the previous commit. Migration 0038 adds a column and a table. The previous release reads `given` where a family let searches leave, and closes
searches when it turns the door.

## Revisit when

The owner chooses an engine, families ask for what the lists do not have, or the deep mode (T17) has to search by itself.
