# What schools ask for

Route `/programs`, for an adult. Code: `apps/web/src/features/programs/`, `apps/web/src/design/cards/`.
Where the sentences come from: [sources and passages](../data/sources.md#passages). Decision:
[ADR 0031](../adr/0031-a-passage-is-tied-to-a-skill-never-a-grade-to-a-grade.md).

## Idea

A box of index cards. The tab of a card is the grade, in the words of its school system. Two cards are never side by side, so that nobody reads
them as a table of equal grades.

## Order on the page

1. What the lesson teaches, in one sentence.
2. What an adult can see at home when the child knows it. This is the only part that needs no school system.
3. Which program a child follows, when the family has a child. "I don't know" comes first in the list.
4. One territory after the other. On a card: whether the text asks for this, what it says in our words, whether a teacher has checked it, then
   where to find it.

## States

| State | What the person sees |
|---|---|
| Checking | "Checking…" |
| A passage | One card. A dashed edge when the text is only close. The sentence says it too |
| A text that nobody could open | "We could not open this text, so we say nothing about it", and its link |
| A territory that was read and is silent | "The texts that we read there do not speak about it." |
| Nobody looked since it was read | "Not looked at again yet." Never "unchanged" |
| A later look: the same, changed, gone | One sentence with its day, under the day of the reading. Changed or gone: the card also says "To be checked again" |
| Signed out, or a child | One sentence, and no request for the texts |
| Server down, unexpected answer | "These texts cannot be shown. Load this page again in a moment." Half an answer is never shown |
| The program of a child: nothing, being changed, written | A sentence under the choice, with the day when it was written |
| Not saved, or changed elsewhere | The choice stays, or the other answer is shown. The sentence says which |
| A grade for which we noted nothing | It is about our notes. Never "the program does not ask for it" |
| The children or the answer cannot be read | No question, or "Cannot tell.", and the texts stay |

## Where the later look is said

Two places were compared. A band at the top of the page lists what moved: it is seen first, and it speaks of texts that the adult has not met yet. A
line on the card, under the day of the reading, is found by the person who is reading that text, and the sentence above it already asks for a new
check. The line was kept.

## Rules to keep

- A grade, a section and a title say their own language to a screen reader.
- The link leads to the passage, not to the first page of the source. Only an `https` address becomes a link.
- The same name of a grade in two territories is two grades.
- The link leads to the card and gives it the focus.
- "Checked" is said only for the label `verified`.
- A new address of a page is declared in `apps/web/Caddyfile` too. The tests of components do not see it, the browser tests do.
