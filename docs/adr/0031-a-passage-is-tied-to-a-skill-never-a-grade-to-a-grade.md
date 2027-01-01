# 0031: A passage is tied to a skill, never a grade to a grade

- Date: 2027-01-01
- State: Accepted
- Ticket: T09-b

## Context

A family wants to know whether a lesson is "for CE1". The same age is not the same program elsewhere, and two programs put the same skill in
different years ([s09](../../references/blueprint/v1/s09.md)). Today one lesson exists, on comparing two unit fractions, and five sources
([ADR 0030](0030-the-registry-of-sources-is-a-file-of-the-repository.md)).

## Options

1. A table of grades: CE1 is Year 3 is grade 3. Easy to read, and false.
2. Each lesson lists its grades. A new lesson on the same skill would repeat the work, and the proof would be lost.
3. A skill of ours, and passages of official texts that speak of it, each with the relation between the two.

## Decision

- Option 3. The module `curriculum` owns skills and passages, in `content/passages.json`. It reads the registry through `sources/public.py`.
- A passage names its source, the grade and the section as they are written there, and their language. It is found by a person with the address,
  the section and, for a file, the page.
- The relation is read from the side of the source. `exact`: it asks for this skill. `broader`: for this skill and more. `narrower`: for a part
  of it. `related`: close, without asking for it.
- What a passage says is in our words, in each language of the interface. No copy of the source.
- `verified` needs the review of the passage, and the source and each text it depends on must be `reviewed` that day. A guide can therefore never
  be enough while nobody has read the program that it explains.
- The label is computed for the day, and not written.
- It is a route for an adult, not an action: an application acts for one child ([ADR 0023](0023-an-adult-reads-facts-and-the-child-knows.md)).

## Consequences

- The page shows four passages and never says that one grade equals another.
- A territory of the registry with no passage is shown too: silence would look like an absence in the program.
- A text that a source depends on is looked at one step deep.
- The lesson itself does not change, and the worksheet still says that it follows no official program.

## Rollback

Go back to the previous commit. Nothing is stored.

## Revisit when

A child follows a program (T09-c), or a second skill has passages.
