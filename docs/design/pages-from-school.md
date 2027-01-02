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
| Give an address | When the door of the family is open. The page comes to the folder of the chosen child: see [from the web](#from-the-web) |
| Text | The text of the page is asked for once, then takes the place of the mat. A page that waits there stays |

"Take a photo" is shown on a device that is touched with a finger.

## What the browser changes before sending

| Page | What leaves |
|---|---|
| A JPEG or PNG that was not changed, not too heavy, not too large | The file as it is |
| Turned or cut, or a type that only the browser opens | A new picture: 4000 points at most on the longest side, without what was cut |
| A PDF | The file as it is |

The name of a file never leaves. The type comes from the first bytes.

## The text, line by line

The page comes back cut in strips. Under each strip, in a field, is what was read: the two things to compare are one above the other, on
every screen. Compared structures: see [T08-d](../tickets/T08/T08-d.md).

| Gesture | What happens |
|---|---|
| Enter, or leave the field | The line is kept when it changed. Enter goes to the next one |
| Empty a line | It is left out, and its strip fades |
| Put back what was read | Only on a line that was corrected |
| Keep mine, Take the other one | When another adult changed the line meanwhile. Both texts are shown, nothing leaves before the choice |
| Close, another child, another text, another page of the document | With a line that is not kept: a warning first. The same gesture again leaves without it |

- A strip has paper around it, so that no fraction is cut. When it is longer than the screen, it is folded, and each fold repeats a little
  of the one before.
- "Hard to read" is said under a score of 60. Above it nothing is promised: the page says that a mistake can look right.
- The words of a web page have no strip. Above them, the page says that pictures and menus did not come, and what `[…]` means.
- A corrected line is blue like a pen, and says "Corrected."
- A PDF is shown in strips too, from a picture that the server made of each page. The pictures come one page at a time, and turning the page
  never leaves the strips of another one. Without a picture, the text stays and the page says to download the document.

| State of the text | What the person sees |
|---|---|
| Asked for, being read | That it takes seconds or minutes, and that the person can come back |
| It did not work | The reason. "Try again" only when that can help |
| Nothing certain | That the text cannot be shown now. Never an empty text |
| No line on the page | That nothing was read, and the two usual reasons |
| A line without an answer | What was written stays, with "Try again" |

## From the web

An airmail envelope under the mat, with its stripes. Code: `ui/FromTheWeb.tsx`, `ui/OnItsWay.tsx`, `ui/Address.tsx`, `design/folder/web.css`.
What the server does: [open an address](../data/addresses.md).

Two structures were compared. A page of settings with a switch, and somewhere else a field, puts what the switch allows out of sight, and gives a place where
a switch is opened "to see". On the mat, an address is a third way to bring a page: the door, what it allows, what the site learns and the field are in one
place. The second one was chosen. The door is for the family and the page for one child, so the door never says a nickname and the button always does.

| Moment | What the person sees |
|---|---|
| Asked for | "Checking…" and no button |
| Nothing certain | That we cannot tell. Never "closed" nor "open", no button, no field |
| Closed | That no address leaves, who closed it and when if somebody did, what opening allows, and one button. No field |
| Open | Who opened it, "you" or "another adult", and when. What the site learns, before the field. "Bring it for Leo", and "Close the door" |
| Given | That it is on its way to the folder of this child. The field is empty and has the keyboard |
| Not taken | Why: not an address, 50 in a day, not allowed, no clear answer. What was written stays |
| Closed meanwhile by another adult | That nothing left, who closed it, and the field goes |
| On its way | In the folder, an empty sheet with a dashed edge: the address, "It waits" or "It is coming". The person can leave and come back |
| It came | "A page came from the web.", and the document in the place of the empty sheet |
| It did not come | One reason for each code of the server. "Try again" only when the same address can give something else. "Take it off the list" always |
| Kept | On the document: "From the web", the day, the address. Under it, the other address when the site sent us on |
| Asked again, the same | "Looked at again", the day, and that the page is still like this. No second document |
| Asked again, changed | The newer version, then the older one right after it. The newer says that nothing was erased. The older says when another one came, and has no button to ask |
| What changed | Only for two web pages, when asked: "New lines" with a full edge, "Lines that went away" with a broken one, 15 of each at most. Otherwise, to open both |
| Asked again, gone | The reason in the list on its way, and that what was kept is still there |
| Addresses out of reach | That we cannot tell which pages come from the web. A document never looks as if a person had sent it |

- "See if it has changed" keeps the keyboard. What the site answers is said at the top of the folder, and why it was not asked, beside the button.
- The words of a web page are a document without "See": there is nothing to look at. "Download" gives a text, never a page that a browser runs.
- Two structures were compared for a page that changed. A list of changes to decide, above the folder, asks for a decision that nobody has to take, and hides the two pages from
  each other. Two sheets that lie together show both, and the usual "Erase" is enough. The second one was chosen. In a search, the order of the search wins.
- An address is never a link, and the name of the site is in bold: a stranger may have written the rest.
- Another child: what was written stays in the field, and what was said about the first child goes.
- While a page is on the mat, the envelope waits out of sight, with what was written in it.
- The usual installation has a second door, which stays closed. The page learns it from the answer to an address, and says who can open it.

### Search for a page

A fold in the same envelope, under the field of the address, once the door is open. Code: `ui/SearchTheWeb.tsx`. What the server does: [search](../data/web-search.md).

Two structures were compared. A page of its own, with a bar at the top and results below, looks like any search engine: the person wants to write in it, and
loses sight of the door and of the child. In the envelope, it is a second way to get an address, after the first one. The second one was chosen.

| Moment | What the person sees |
|---|---|
| Not allowed | "No search leaves", who stopped it and when if somebody did, that nobody writes the search, and one button |
| Allowed | Three kinds of page, the classes by country, the exact words, and what the engine learns. "Any" class at first, in the language of the page |
| Which searches are possible is not known | That we cannot tell. No search, and "Stop searches" stays |
| Found | How many, for which words, and that nobody has opened them. Slips with a broken edge: a title, the address, an extract, and "Bring it for Leo" |
| Brought | That it is on its way, on the slip. The rest is as for any address |
| Nothing found, 20 in a day, no clear answer | One sentence each. A failure is never "nothing found" |
| Stopped meanwhile by another adult | That nothing left, who stopped it, and the form goes |
| Invented engine | That it is invented before, and that these pages do not exist after |

- No field, on purpose. The class of the child is not filled in: the adult says it.
- "Allow" and "Stop" are two buttons. One that changed its word under the finger would undo the first press with the second.
- After "Allow searches", the keyboard is on the whole fold: what it holds is still being asked for.

## Let a page leave

A permission slip under the text, cut along dashes like the ones that a school asks a parent to sign. Code: `features/page-permission`, `design/permission/`.
What the server checks: [pages in a lesson](../ai/pages-in-a-lesson.md).

Two places were compared. A list of all the pages with a box to tick is quick, and nobody reads what they tick. Under the text, the adult has just read and
corrected these words, and can take out a name. The second one was chosen.

| Moment | What the person sees |
|---|---|
| No yes yet | Who receives the page, why, the exact words that leave, "Look for names", and that what has left cannot be called back. Then one button |
| Yes | The day, that it leaves with the next lesson, who receives it, and "Take it back" |
| Corrected since, or another recipient | Why the yes ended, and the slip again with the new words |
| Too many pages, or too long | The limit, and two ways to make room |
| The page changed elsewhere | To load it again. No yes was kept |
| Nothing certain | That we cannot tell. Never a yes nor a no |

When the recipient is invented, the slip says that nobody receives the page. A page without a word has no slip.

## Find a page

The search is on the folder itself. It takes out of it what was not found, and nothing else opens.

Two structures were compared. A list of results beside the folder shows the same documents twice, and "Erase" or "Text" only in one of them.
The folder that gets thinner keeps one place for each document. The second one was chosen.

| Moment | What the person sees |
|---|---|
| Before | One field, and in which order the pages come |
| Found | The documents that hold them, the best first. Under each one, the lines beside a strip of yellow marker, and "Open page 3" |
| Close by its meaning | After the others, three pages at most. A dotted line, no marker, and "Perhaps, by its meaning" above the lines. The button says it too |
| Meaning not searched, or not read yet | One sentence each, beside what was found by words |
| Opened | The text at that page. The line has the keyboard and the marker, and comes back when the strips push it down |
| Nothing found | That no page that was read holds them. Never "there is no such page" |
| Some documents have no text | How many, and how to have them read, whether something was found or not |
| No letter, not allowed, no clear answer | One sentence each. The words stay, and the whole folder is there |

- "Show every document" brings the folder back, and the keyboard goes to the field.
- A page that is only close is never counted as found: with no page that holds the words, the first sentence still says so.
- Two places were compared for it: a second list under the folder, or under its own document. The second one keeps one place for each
  document, so each page says itself how it was found.
- An answer is never shown after another question, nor for another child.
- The lines are those of the moment when the question was asked. A correction made since is seen after asking again.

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

An address of the real web through this page. A real telephone and its camera, the format HEIC, Firefox, Safari, a real screen reader, an adult who has never seen the page.
A line that the program did not see cannot be added, and lines cannot change places. Known limits: no percentage while sending, and changing the language loses the pages that wait.
