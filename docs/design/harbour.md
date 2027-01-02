# The harbour

`/learn`, when the child chose it. Code: `apps/web/src/features/lesson/ui/Loading.tsx`, `model/useCarry.ts`, `apps/web/src/design/harbour/`.
Decisions: [ADR 0063](../adr/0063-a-place-changes-the-gesture-and-never-the-judge.md) and [ADR 0064](../adr/0064-the-place-of-a-child-is-theirs-alone.md). The other places: [the workshop](workshop.md), and the mat, with what is true in all of them: [lesson page](lesson.md).

## Idea

A boat waits at the quay, with a snail for a captain: it carries its house, and it is never in a hurry. The child takes the piece of their answer and puts it on the
boat. In the first ten seconds: read one question, lift one thing, put it down on the water.

## What differs

| | [The mat](lesson.md) | The harbour |
|---|---|---|
| Space | One column, on a cutting mat | The land on one side, the sea until the edge of the screen on the other. On a phone, the sea is under the quay |
| Main gesture | Mark an answer, then confirm it | Take a piece, then put it on the boat, or pull it there |
| Progress | The number of the answer | One parcel on board for each question found |
| End | A sentence | The boat raises its sails and leaves with what it has |

In gray, side by side, one cannot be taken for the other: checked on pictures.

## Structures compared

| Structure | Verdict |
|---|---|
| Strips become planks, and each one found builds the boat | Rejected: the question speaks about strips and pizzas, and a boat that is not finished looks like a failure |
| A boat that carries what was found | Chosen: a boat with two parcels is a boat with two parcels |

Third direction: [the workshop of proofs](workshop.md), where a sentence is built with two pieces. The third place of the blueprint is [the studio](studio.md), where nothing is judged.

## States

Those of the [lesson](lesson.md#states), and:

| State | What the child sees |
|---|---|
| Nothing in hand | "Put a piece on the boat". If they try: "Take a piece first." |
| A piece in hand | It is lifted, its edge is thick, it says "In your hands", and the boat names it. A second touch puts it down |
| Pulled and dropped elsewhere | It goes back. Nothing is sent |
| Answer on its way | "Checking…" on the boat. Nothing can be taken or sent again |
| Nothing found yet | "The boat is still empty." |

## Rules to keep

- A touch on a piece never answers. Only the boat does, and "I don't know", which is a button with its own words.
- With a finger, a piece can be pulled only once it is taken: before that, a finger on it moves the page.
- The keyboard order is the order of the page: the two pieces, the boat, then the two other buttons.
- The boat moves a little. For a person who asked for less movement, it does not. There is no sound.
- The captain says nothing. The teacher that the child chose gives the tip, as on the mat.
- Under the lesson, one button for each place says where one can work. The full one is where the child is. The place changes at once, and the keyboard goes to the question.
- Before the place is known, the page says "Checking…" on plain paper. It never shows a place that would change under the child.

## Not checked

A child, a real phone, a real screen reader, zoom at 200 percent, right to left. On paper: [the worksheet](worksheet.md).
