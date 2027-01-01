# 0036: Pages that hold the words come first, then the closest by meaning

- Date: 2027-01-01
- State: Accepted
- Ticket: [T10-d](../tickets/T10/T10-d.md)

## Context

[ADR 0035](0035-the-meaning-of-a-page-belongs-to-one-version-of-its-text.md) shows the pages that hold all the words, then three that are close
by their meaning. The blueprint proposes one order for both, by reciprocal rank fusion with the constant 60. Nothing had been measured.

## Options

The rule of decision was written and committed before the first figure: see the ticket.

| Of 288 questions | Right page shown | English | French | Spanish | Arabic |
|---|---|---|---|---|---|
| Words, then the order of the meaning | 271 | 72 | 69 | 68 | 62 |
| Words, then the fusion of both orders | 227 | 54 | 55 | 60 | 58 |

## Decision

Nothing changes: words first, then the meaning alone. The fusion finds fewer pages in each language, so it fails the rule.

The cause is in the small words. With the constant 60, a page that holds one of them passes before a page that is only the closest by its
meaning. In English, French and Spanish, each of the 24 questions in other words has such a page. PostgreSQL does not count how rare a word is. Lists of small
words for each language would help, and the search does not know in which language a family writes.

## Consequences

The search stays as it is, in two lists that a person can tell apart: "holds your words" and "perhaps". The measure stays too, and runs on GitHub
at each push, with both orders, so the next model or the next idea is compared on the same table.
Failure path and migration: none, no code of the application changes. Rollback: previous commit.

## Revisit when

A model that puts results in order is tried, or the tutor searches too (T12): it reads passages, not pages, and may need more than three.
A new idea is judged on new questions: these ones have been seen.
