# 0050: The owner is named on the computer, never from a page

- Date: 2027-01-01
- State: Accepted
- Ticket: [T12-f3](../tickets/T12/T12-f3.md)

## Context

One person reads the alerts of every child. Until now the application knew only adults of a family. A parent who became that person by mistake or on purpose
would read the alert of their own child, which is what [ADR 0049](0049-an-alert-is-never-given-up-and-the-family-does-not-see-it.md) forbids.

## Options

| | A role in the sign-in service | An address in a setting | A row that a command writes |
|---|---|---|---|
| Who can change it | Whoever administers the accounts | Whoever edits `.env` | Whoever has the password of the structure of the database |
| What can go wrong | A role given with a group, read from an old token | The address of somebody in a file, and a service that lets a person change theirs | The command is forgotten: nobody reads the page, and the e-mail still leaves |
| When it stops | At the next token | At the next start | At once |

## Decision

- **One row, in `iam.owner`.** No process of the application has a right on it. A command writes it: `learniverse.entrypoints.owner`.
- **The database decides, not the page.** Each function asks who is there. A disabled account, or a child on the browser of the owner, is nobody.
- **Another adult learns only who the page is for**, and the command with their own identifier. It is worth nothing without the computer.
- **The owner reads the nickname of a child who asked for help, and of no other.** One rule on the profiles allows it, inside a function only.
  The test that looks for holes knows this rule by its name, and counts it as a hole for any other role.
- **An alert that was read needs no letter.** One that was not read stays first, however many there are. Of the others, the last fifty are shown.
- **The letter holds the address of the page**, still not who or why.

## Consequences

The owner keeps their own family and sees no other one. Nothing else in the application is opened by this row.
One person only: if they are away, nobody reads. A second one is still open, see R1.
Nobody is told that an alert was read, not even the child.
Migration: 0031 adds a table, a column, three functions and a rule, and replaces one function. The previous release goes on, and would still send a letter for an alert that was read.
Failure path: the page cannot read the alerts. It says so, and that this does not mean that there are none.
