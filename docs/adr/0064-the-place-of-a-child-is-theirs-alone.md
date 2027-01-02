# 0064: The place of a child is kept for them alone

- Date: 2027-01-02
- State: Accepted
- Ticket: [T15-b](../tickets/T15/T15-b.md). It changes one point of [ADR 0063](0063-a-place-changes-the-gesture-and-never-the-judge.md): the place was in the address of the page

## Context

A child who chose the harbour was on the mat again at the next visit. A family shares a computer, and a child uses several ones.

## Options

1. Keep the place on the device. A brother would find it, and another device would not.
2. Keep it in the address only. It is lost at each visit from the sheet.
3. Keep it on the server, in the profile of the child.

## Decision

- **Option 3**, as for the teacher that a child chose ([ADR 0015](0015-a-child-chooses-a-written-teacher.md)). `learn.chosen_worlds` holds one name for each child.
- **One source.** The address says nothing about the place any more. An old address with `world=` opens the lesson where the child chose to work.
- **The module `learners` owns it**, with the other preferences. The lesson does not read it: ADR 0063 stays true, and the judge still ignores the place.
- **Only the child reads it.** Not the adult, not a brother or a sister. Where a child likes to work says nothing that a family must act on, and a list of it would look like a follow-up.
- **No MCP tool.** `world_get` and `world_choose` are actions of the page, each with its own right. An assistant draws no place, and would move a child who did not ask.
- **The page obeys at once, then the server keeps.** Two wishes never travel together: the last one leaves when the first one is answered.
- **The place is not drawn before it is known.** A place that changes under the child would take away what they are doing. After five seconds without an answer, it is the mat.

## Consequences

- A choice that may be lost is said: "We are not sure that this place is kept for next time." The child goes on where they are.
- When the place cannot be read, the lesson is on the mat without a word: both places ask the same thing, and the two buttons tell where one is.
- A new place is a name in `modules/learners/domain.py` and in `shared/world.ts`, without a migration. Since [ADR 0065](0065-a-place-has-its-own-page-on-paper.md), it also needs a worksheet.
- A page of this release with the previous API works: every visit starts on the mat, and a choice says that it is not sure.

## Rollback

Go back to the previous commit. Migration 0039 adds a table that the previous release does not use.

## Revisit when

An adult asks to choose a place for a child who cannot, or the preferences of a child become many: one table for each would be too much.
