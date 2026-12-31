# Worksheet and answer key

Routes `/print` and `/print/answers`. Code: `apps/web/src/features/worksheet/`, `apps/web/src/design/paper/`.
Decisions: [ADR 0024](../adr/0024-a-worksheet-and-its-key-are-two-answers.md), and [ADR 0025](../adr/0025-the-renderer-prints-our-own-page.md)
for the PDF, which is this page printed by the server.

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
| Sheet or key received | The buttons "Print" and "Download the PDF", then the sheet as it will be on paper |
| PDF being made | "The PDF is being made…". Pressing again does nothing |
| PDF not made | "The PDF cannot be made now." and that "Print" still works |
| Signed out, server down, unexpected answer | "The worksheet cannot be shown.", what to do, no button |
| A child asks for the key | "The answer key cannot be shown." and that it is for an adult |

## Rules to keep

- The class of the sheet is `printed`. `paper` is a part of the drawing of a strip.
- 15 mm of margin, strips of 15 cm, the same on A4 and on Letter.
- An exercise is never on two pages. A title is never alone at the end of one.
- A colour never says something alone: each strip has its fraction next to it.
- Nothing on the worksheet, and nothing in what the browser received for it, says which side is right.
- A change of the sheet changes four pictures of reference. Look at them before you keep them: [how](#change-the-pictures-of-reference).
- The sheet says its version and that no teacher has reviewed it.

## Change the pictures of reference

After a change that you want, with the application running. On Linux, `chmod a+w` the folder first. Then look at each picture
before you commit it.

```bash
docker compose run --rm --build -v ./apps/web/tests/e2e/references:/repo/apps/web/tests/e2e/references e2e worksheet-pdf --update-snapshots
```

## See a new drawing in the PDF

A file that was made is given for one day. To make it again now, with the application running:

```bash
docker compose exec postgres psql --dbname learniverse --command "TRUNCATE exports.files"
```

## Not checked

A real printer, Firefox, Safari, a child, a teacher, a larger font chosen by the person, right to left.
