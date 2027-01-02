# The workshop of proofs

`/learn`, when the child chose it. Code: `apps/web/src/features/lesson/ui/Concluding.tsx`, `ui/Trail.tsx`, `model/useSentence.ts`, `apps/web/src/design/workshop/`.
Decisions: [ADR 0063](../adr/0063-a-place-changes-the-gesture-and-never-the-judge.md) and [ADR 0064](../adr/0064-the-place-of-a-child-is-theirs-alone.md). The other places: [the mat](lesson.md), and
[the harbour](harbour.md).

## Idea

Two pieces hang on a wall with holes. Under it, on a table, a sentence has two gaps: "The piece ? is longer than the piece ?." The child fills them, reads what they are
about to say, and concludes. In the first ten seconds: read one question, touch one piece, and see it written in a sentence.

## What differs

| | [The mat](lesson.md) | [The harbour](harbour.md) | The workshop |
|---|---|---|---|
| Space | One column, on a cutting mat | The land, then the sea | A wall, then a table under it until both edges of the screen |
| Main gesture | Mark an answer, then confirm it | Take a piece, then put it on the boat | Fill a sentence with both pieces, turn it around if needed, then conclude |
| Progress | The number of the answer | One parcel on board for each question found | One paper on a red thread for each question found. On a wide screen, the thread goes down along the wall |
| End | A sentence | The boat leaves with what it has | The thread is tied |

In gray, one cannot be taken for another: checked on pictures of the three.

## Structures compared

| Structure | Verdict |
|---|---|
| A board with two columns, "proved" and "not proved", where the pieces are sorted | Rejected: it is the board of an office, and a piece alone proves nothing here. Only the comparison of the two does |
| A sentence with two gaps | Chosen: the order of the pieces is the answer, so the server judges the same thing, and the child reads a whole comparison before they say it |

The blueprint opens one piece at a time on a phone. Here both stay in view, because a length is compared with another one. That rule is for a document to read, in a lesson of history.

## States

Those of the [lesson](lesson.md#states), and:

| State | What the child sees |
|---|---|
| Nothing in the sentence | Two gaps with a question mark. If they conclude: "Put the two pieces in the sentence first." |
| One piece in the sentence | It is written in its gap, and its card says "In your sentence". A button turns the sentence around |
| Both pieces | The whole sentence, to read again. Touching a card takes it out, and the next one goes to the gap that is left |
| Answer on its way | "Checking…". The sentence does not change any more |
| Nothing found yet | "No clue yet. Your trail starts here." |

## Rules to keep

- Only "This is my conclusion" sends an answer, and "I don't know", which is a button with its own words.
- A touch is enough for each step. There is nothing to pull, so nothing needs another way for the keyboard.
- Each change of the sentence is said to a screen reader, whole.
- A sentence is written once for strips and once for pizzas, in each language. It is never glued from words that would not agree.
- No word is read through the holes of the wall: what is written has paper or a plain wall under it.
- Nothing moves, and there is no sound.

## Not checked

A child, a real phone, a real screen reader, zoom at 200 percent, right to left. On paper: [the worksheet](worksheet.md). Facsimiles, dates and a magnifier for the origin of a document wait for a
lesson of history.
