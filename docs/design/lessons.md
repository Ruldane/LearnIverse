# A lesson to read before the child

Route `/lessons`, for an adult. Code: `apps/web/src/features/lesson-draft/`, `apps/web/src/design/copy/`. What the server says and refuses:
[lessons that a model writes](../ai/lesson-drafts.md#read-a-draft-and-decide). Decision:
[ADR 0047](../adr/0047-an-adult-accepts-and-can-take-it-back.md). Compared structures: [T12-e2](../tickets/T12/T12-e2.md).

## Idea

The copy of a teacher. On the left, what the child reads, with the same strips. In the margin, behind a red line, what helps an adult to judge: the
passage on which an explanation rests, and each right answer. One decision, after the lesson. On a narrow screen, a note comes under what it
speaks about.

## States

| State | What the person sees |
|---|---|
| No lesson yet | One sentence, then what leaves: no page from school, or each one whole, who receives it and "Take it back". Then the language and "Ask for a lesson" |
| A page whose yes ended | Its words, why it no longer leaves, and "Remove it from this list" |
| What leaves is not known | That it cannot be shown. There is no button to ask |
| A page was taken back during the writing | That this lesson was thrown away, and another try |
| Being written | That it can take a minute, and that the person can leave. The page follows the work, every 1 to 5 seconds |
| It did not work | The writer cannot be reached, the limit of today is reached, or nothing usable. Then another try |
| Written | That the child does not see it, who wrote it, what our program checked and what it cannot. Then the lesson, and two buttons |
| Accepted | That it is the next lesson of the child. The lesson stays, with "Take it back" |
| Refused, or taken back | One sentence, and "Ask for another lesson". The lesson is no longer shown |
| Another adult decided before | Their decision, and that it was changed elsewhere |
| A request without an answer | It is sent once more. Then the page says that it does not know, and what was there stays |
| Server down, unexpected answer, child not found | "This lesson cannot be shown." and "Look again". Never "no lesson yet" |
| Signed out, or a child | One sentence, and no request for a lesson |

## Rules to keep

- Nobody asks before the pages that leave are on the screen. Their text is never cut, and never scrolls in a frame of its own.
- In the margin, a page from school is not shown as one of our texts, and nobody says its language.
- "Checked" is said about the form, the numbers and the answers, never about a sentence. The page says that no teacher has read it.
- When no model wrote the lesson, the page says so. An adult never believes that they judge an AI when they do not.
- What each button changes is written above it. A refusal is final, and that is said before.
- Another child starts from nothing: the lesson of the first one leaves before the answer about the second one comes.
- The words of a lesson say their own language to a screen reader. The notes of the margin follow the language of the page.
- After a gesture, the keyboard continues on the sentence that says where the lesson is.

## Known limits

- A word cannot be corrected: the adult accepts all of it or refuses it. An older lesson is not shown again.
- "Accept it" asks for no second gesture, because "Take it back" stops the lesson at once.

## Not checked

An adult of a real family, a teacher, a real screen reader, a real phone, zoom at 200 percent, right to left, print.
