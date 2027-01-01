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
3. One territory after the other. On a card: whether the text asks for this, what it says in our words, whether a teacher has checked it, then
   where to find it.

## States

| State | What the person sees |
|---|---|
| Checking | "Checking…" |
| A passage | One card. A dashed edge when the text is only close. The sentence says it too |
| A text that nobody could open | "We could not open this text, so we say nothing about it", and its link |
| A territory that was read and is silent | "The texts that we read there do not speak about it." |
| Signed out, or a child | One sentence, and no request for the texts |
| Server down, unexpected answer | "These texts cannot be shown." Half an answer is never shown |

## Rules to keep

- A grade, a section and a title say their own language to a screen reader.
- The link leads to the passage, not to the first page of the source. Only an `https` address becomes a link.
- "Checked" is said only for the label `verified`.
- A new address of a page is declared in `apps/web/Caddyfile` too. The tests of components do not see it, the browser tests do.
