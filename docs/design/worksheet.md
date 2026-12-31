# Worksheet and answer key

Routes `/print` and `/print/answers`. Code: `apps/web/src/features/worksheet/`, `apps/web/src/design/paper/`.
Decision: [ADR 0024](../adr/0024-a-worksheet-and-its-key-are-two-answers.md).

## Idea

The paper is a place to do something, not a picture of the lesson. Strips are long, start at the same edge and wait for a colour.
Compared structures and the first ten seconds: see [T07-a](../tickets/T07/T07-a.md).

## From the gesture to the paper

| On the screen | On paper |
|---|---|
| Choose a piece | Circle the bigger fraction |
| Look at the strips | Colour one part of each strip |
| Cut a strip | Cut a whole strip with a pencil |
| Say how you chose | Two lines and room to write how you know |

## States

| State | What the person sees |
|---|---|
| Checking | "Checking…" and nothing to print |
| Sheet or key received | The button "Print", then the sheet as it will be on paper |
| Signed out, server down, unexpected answer | "The worksheet cannot be shown.", what to do, no button |
| A child asks for the key | "The answer key cannot be shown." and that it is for an adult |

## Rules to keep

- The class of the sheet is `printed`. `paper` is a part of the drawing of a strip.
- 15 mm of margin, strips of 15 cm, the same on A4 and on Letter.
- An exercise is never on two pages. A title is never alone at the end of one.
- A colour never says something alone: each strip has its fraction next to it.
- Nothing on the worksheet, and nothing in what the browser received for it, says which side is right.
- The sheet says its version and that no teacher has reviewed it.

## Not checked

A real printer, Firefox, Safari, a child, a teacher, a larger font chosen by the person, right to left.
