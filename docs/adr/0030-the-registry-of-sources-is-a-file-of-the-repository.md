# 0030: The registry of official sources is a file of the repository

- Date: 2027-01-01
- State: Accepted
- Ticket: T09-a

## Context

The application may say that a lesson follows a program only when somebody can open the source and find the passage
([s09](../../references/blueprint/v1/s09.md)). The blueprint draws three tables, `sources.registry`, `sources.versions` and
`sources.rights`. Today there are five entries (measured). They are written by the people who build the application, and no page writes one.

## Options

1. The three tables, filled by a migration for each change. Other tables can point to them. But a correction of one date is a migration, and
   the reason of a change is far from the change.
2. One file in the module, checked when the process starts. A change is read line by line before it is accepted, and its history is the one
   of Git. Nothing in the database can point to it with a foreign key.
3. A service that other people edit. Nobody asked for it.

## Decision

- Option 2, `modules/sources/content/registry.json`.
- An entry is one edition and its `id` never changes. A new edition is a new entry, and the old one names it in `replaced_by`: what was built on
  the old one can still say what it was built on.
- Seven rights, each one `allowed`, `refused` or `unknown`. `allowed` needs the page that says it and the day when a person or an agent read
  it. Naming a license that nobody opened allows nothing.
- `review` holds a name, a day and an end. It is empty everywhere: nobody qualified has read these sources (risk R4).
- The state is computed for a day, and not written: a review ends without a change of the file.

## Consequences

- A bad entry stops the API at its start. The tests read the same file, so it is refused before.
- To say that a source changed needs a new version of the application. Acceptable while a source changes once a year.
- Some official sites refuse programs that read them, see [fractions](../../references/curricula/fractions.md). A person has to open these pages.

## Rollback

Go back to the previous commit. Nothing is stored.

## Revisit when

The application watches the sources by itself (T14), a table needs a foreign key to a source (T10), or somebody outside the team writes an
entry.
