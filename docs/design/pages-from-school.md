# Pages from school

Route `/library/import`, for an adult. Code: `apps/web/src/features/imports/`, `apps/web/src/design/folder/`.
What the server keeps and refuses: [documents](../data/documents.md). Decision: [ADR 0027](../adr/0027-documents-in-the-database.md).

## Idea

The application lies on a cutting mat, so a page from school is put on that mat, cut, and goes in the yellow folder of one child. One
page at a time. Compared structures and the first ten seconds: see [T08-b](../tickets/T08/T08-b.md).

## From the gesture to the folder

| Gesture | What happens |
|---|---|
| Choose files, take a photo, drop, paste | Each page waits. The first one is on the mat |
| Turn | A quarter to the right. The cut turns with the page |
| Pull an edge, touch the page, or use the arrows | The nearest edge moves. Each edge is a native slider with a name |
| Keep it for Leo | The page is prepared, then sent. The child cannot be changed meanwhile, and "Stop" stays |
| See, Download, Erase | In the folder. Erasing asks once more, and the keyboard waits on "No" |

"Take a photo" is shown on a device that is touched with a finger.

## What the browser changes before sending

| Page | What leaves |
|---|---|
| A JPEG or PNG that was not changed, not too heavy, not too large | The file as it is |
| Turned or cut, or a type that only the browser opens | A new picture: 4000 points at most on the longest side, without what was cut |
| A PDF | The file as it is |

The name of a file never leaves. The type comes from the first bytes.

## States

| State | What the person sees |
|---|---|
| Checking | "Checking…" and no button |
| Signed out, child, adult without a child, server down | One sentence each, no button |
| Empty mat | Four corners, and the two ways to begin |
| PDF on the mat | That its pages are not shown, and that it keeps what is written inside it |
| Not a page | What the application takes. Nothing was sent |
| Preparing, sending | One sentence and "Stop" |
| Kept, or already kept | The name of the child. Only after the answer of the server |
| Refused, or not prepared | What happened and what to do. The page stays on the mat |
| No clear answer | The same, and the folder is read again |
| Folder out of reach | That it cannot be shown. Never "Nothing yet." |

## Rules to keep

- "Kept" is said only after an exact answer of the server, and with the name of the child.
- A page is never shown under the name of another child, even while waiting.
- A new picture is made in a worker. In the page itself, the browser sometimes waited 7 seconds before it wrote the picture.
- Pictures are drawn in a `canvas`: the security policy of the page refuses addresses made by the browser.
- A sentence with a nickname stays in one element, with the nickname in `bdi`.

## Not checked

A real telephone and its camera, the format HEIC, Firefox, Safari, a real screen reader, an adult who has never seen the page.
Known limits: no percentage while sending, and changing the language loses the pages that wait.
