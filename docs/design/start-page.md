# Start page

Route `/`. Code: `apps/web/src/routes/start/`, `apps/web/src/design/sheet/`.

## Idea

The product starts from a photographed worksheet, so the page is a worksheet being filled in. What works is answered in
pen. What does not exist yet is a line left empty. The answers use the handwriting taught at school in the language of the
page (Playwrite FR, Playwrite US). The printed text uses Andika, drawn for people who are learning to read.

This is the entry of the product, not one of its learning universes. Those are designed in T04 and T15.

## Structures compared

| Structure | Verdict |
|---|---|
| Status page with one card per service | Rejected: a dashboard, it speaks to an operator |
| Worksheet with numbered questions | Chosen: one reading order, no layout change on a phone |

The answers of an adult about a child are a sentence to complete, one child and one subject at a time. A table of all children
and all subjects was rejected: it compares children, and it does not fit a phone.

The teachers stay in place after the choice, so that changing is the same gesture as choosing. A window that opens to choose
was rejected: it hides the problem. The characters are things of a pencil case, because a face of a person would lie.

## States

| State | What the person sees |
|---|---|
| Checking | "Checking…" in pen |
| Server answers | "Yes, it answers." in pen |
| Server stopped, slow or replaced by another page | "No, it cannot be reached." in red, what to do, and the button |
| Signed out | "Not yet." and the link to sign in |
| Signed in | "Yes, you are." and the button to sign out |
| Session unknown | "Impossible to say." in red, and no action |
| Family space, signed out | "Sign in first." and no action |
| Family space, not opened | "Not opened yet." and the button. After it, the keyboard continues on the answer |
| Family space, open | "Yes, it is open." and who can enter |
| Who is learning, no space yet | "Open the family space first." |
| Nobody yet | "Nobody yet." and one field for a nickname. After each child, the keyboard is ready for the next one |
| Children | One handwritten line per child and the button to open their profile |
| Nickname already used, or not possible | One sentence with a red line. What was written stays in the field |
| Assistants | Next to each child, a button that opens them to the assistants of the adult. The page says which child is open and shows the two values to copy. When the server gives no exact answer, only stopping is offered |
| How a lesson starts, for adults | A sentence to complete under the children: child, subject, then three choices. "Nothing written yet", "Not written down yet" or "Written down" |
| Used today in maths, for adults | Under what is written for this child. The problem and the next lesson, each with one reason: "Because “A challenge” is written above." Asked again after each change. If a lesson is open, one sentence says that it goes on first |
| A change to think about, for adults | Under what is used today, only when the lessons do not agree any more with what is written. The day of the last writing and the facts since then, then what the change would give. Two buttons of the same weight, with the words of the list: "Change to “The class lesson”", "Keep “What was missed”". After one of them, the keyboard goes to "Write it down". Nothing for the child |
| What was done, for adults | One child at a time, the lesson then the problem. One line for each lesson: the day, how it ended, the number of answers. The answers come after a gesture, as facts: "1/3 or 1/6: chose 1/6, not the bigger piece." What the child said is between quotation marks. Never a level |
| What was answered to the problem | One line for each time, like a lesson. After a gesture, the story once, then each question and what was said: "Answered “8”. This is not the answer." No answer is explained, and nothing is said about the child |
| What is remembered, for adults | Above the lessons, once one is finished: what the skill is, on how many days it was found without help, and from which day to do it again. Then that earlier is fine, and that no teacher has checked these waits. Never a level, a colour or a bar. See [ADR 0051](../adr/0051-a-skill-is-remembered-from-days-apart.md) |
| Lessons out of reach | "The lessons cannot be shown." in red. Never "No lesson yet." |
| Changed somewhere else | One sentence with a red line, and what is written now |
| In a child's profile | Their nickname only, and the way back to the adult, with the password |
| Teacher, for a child | "Choose who helps you." and three characters side by side. After it, "Pico helps you.", a circle in pen, and the sentence of this teacher under them |
| Teacher, for an adult | "Each child chooses." |
| Choice without a clear answer | One sentence with a red line, and who is chosen now |
| Teachers out of reach | "Your teachers cannot be shown." in red. The problem stays |
| First problem, for a child | "One question at a time." in pen. On a slip of paper, what happened to the answer before, then the story in large print and the help when it comes. Under it, what to find, one field or a few choices, "This is my answer" and "I don't know". Never why this problem |
| Not a whole number, or nothing chosen | One sentence with a red line. What was written stays in the field. It is no mistake, and nothing leaves |
| A fair share, after a difficulty | Four plates with one biscuit each, and eight biscuits under them. The sentence above says the same |
| End of the problem | "Finished. You found each answer." and the invitation to tell somebody how. Or "That's enough for this time." and one way to do it. Then "Do it again" |
| Problem without a clear answer | One sentence with a red line, and the question where the problem is now |
| Used today, for a child | Under the button of the lesson. One sentence on what the next lesson starts with, or that one is open. From which day to do it again. Then what counts in general, and to ask the adults. Out of reach: "This cannot be shown.", and the button stays |
| Lesson, for a child | "A lesson on fractions." and the link to the [lesson page](lesson.md) |
| Lesson, for an adult | "A lesson waits in each profile.", what it does, and that no teacher has reviewed it |
| Worksheet, for a child | "One worksheet on fractions.", what to take, and the link to the [worksheet](worksheet.md) |
| Worksheet, for an adult | "One worksheet on fractions, and its answer key apart." and the two links. Signed out, no link |
| Page from school, for an adult | "Keep it for one child." and the link to the [folders](pages-from-school.md). Signed out, no link |
| Page from school, for a child | "An adult keeps it for you." and no link |
| A lesson from an AI, for an adult | "Ask for it, then read it first." and the link to the [lessons](lessons.md). Signed out, no link |
| A lesson from an AI, for a child | "An adult reads it before you." and no link |
| Problem out of reach | "Your problem cannot be shown." in red, and what to do |
| Profile out of reach | "This profile is closed." in red, and the way back |
| Opening without a clear answer | One sentence with a red line. Trying again never makes two spaces |
| Sign-in failed, service down, sign-out incomplete | One sentence with a red line, with what to do |

The answer about the server is announced to screen readers. Color is never the only sign.

## Rules to keep

- What a child has to read slowly is printed, not handwritten.
- Handwriting for short answers only. Its baseline sits on a strong line: change `--u`, never the font size alone.
- Fonts are served by the application. The content security policy refuses any other origin and any inline style.
- The language is in the address (`?lang=fr`), then taken from the browser. Nothing is stored on the device.
- Signing in is a link and signing out a form: both work without our script.
- The page of Keycloak takes our colors, `infra/identity/theme/`. No template is copied.
- Opening a profile and going back with the browser both ask the server again: nothing of the adult stays on the page.
- A nickname can be written in any script. Its direction comes from the text, `dir="auto"`.
- Light theme only for now.

## Not checked

A real screen reader, zoom at 200 percent, a native speaker's review. Right to left waits for the first such language.
