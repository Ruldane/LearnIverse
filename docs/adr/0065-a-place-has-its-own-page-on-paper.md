# 0065: A place has its own page on paper, and the page is asked by the name of the place

- Date: 2027-01-02
- State: Accepted
- Ticket: [T15-d](../tickets/T15/T15-d.md)

## Context

A lesson has three places, each with its own gesture ([ADR 0063](0063-a-place-changes-the-gesture-and-never-the-judge.md)). The worksheet had one: circle the bigger fraction.
The server writes the instructions, and the page draws them. The PDF is printed from what the server wrote ([ADR 0025](0025-the-renderer-prints-our-own-page.md)). And
where a child works is theirs alone ([ADR 0064](0064-the-place-of-a-child-is-theirs-alone.md)).

## Options

1. Another drawing around the same words. The child would do the same thing in another frame: a theme, and not a place.
2. The page chooses the words. The PDF and the assistant would then read other words than the screen.
3. The server gives one document for each place. It holds the name of the place, and the page draws it from there.

## Decision

- **Option 3.** `world` is a field of the worksheet, and a parameter of its address: `mat`, `harbour`, `workshop`, or `chosen`.
- **`chosen` is the place of the child of the session.** For an adult, it is the mat, and nothing says that a child works elsewhere. Anybody can name one of the three.
- **Without a name, it is the mat.** The page of the previous release draws one sheet only, and would put the words of a harbour around it.
- **Same exercises, same version, one answer key.** The key names fractions, not gestures. It stays right for the three sheets.
- **`worksheet_get` gives the words of the mat, and the address of the mat.** With an address that follows the child, an assistant would speak of a circle in front of a boat.
- **A sheet that was named stays in the address**, with another paper and another language. It is not kept as the place of the child.

## Consequences

- The renderer did not change: it prints the document that it receives. Two places are two documents, so two files are kept.
- The harbour lies on its side. A4 and Letter have the same strips of 15 cm, and the sea takes the rest.
- A new place needs its four instructions in each language: a test refuses a place without them.
- Six pictures of reference for the worksheet in place of two.

## Rollback

Go back to the previous commit. No table and no file changes. An address with `world=` still opens the sheet of the mat.

## Revisit when

A place needs other exercises than the two others, or a teacher says that a key must show the gesture too.
