# What the search finds

Measured on 2027-01-01, with the model of [ADR 0034](../adr/0034-a-local-model-chosen-by-measure.md). To replay it: [checks](../quality/checks.md#search).
Questions: `apps/encoder/evaluation/school/`. Code: `apps/backend/tests/evaluation/`. Decision: [ADR 0036](../adr/0036-words-first-then-meaning.md).

## Pages shown, of 24

A page counts when a person sees it at once: among the first three that hold all the words, or among the three "perhaps".

| | English | French | Spanish | Arabic |
|---|---|---|---|---|
| `remembered`: words of the page | 24 | 24 | 24 | 24 |
| `mixed`: some words of the page, some not | 24 | 24 | 24 | 24 |
| `question`: in other words, at most a small one in common | 24 | 21 | 20 | **14** |
| All, of 72 | 72 | 69 | 68 | 62 |

The plan asks for 90 % in each language. Arabic has 86 %, and 58 % when the question is in other words. The other models of ADR 0034 do better in Arabic,
and worse in the three other languages.

## With and without each half

| Of 288 | Shown | In the first place |
|---|---|---|
| Words alone | 96 | 96 |
| Meaning alone | 271 | 236 |
| **Words, then meaning: the search** | **271** | **236** |
| Words, then both in one order | 227 | 202 |

- **One order for both is worse.** A question holds small words, such as "un" or "de". In English, French and
  Spanish, for each of the 24 questions in other words, another page holds one of them, and it then passes before the right one.
- **On these short pages, the words add nothing to the meaning.** They do on a full sheet: of 26 sheets where a first name is said once among
  16 other sentences, the words find 26 and the meaning alone shows 23. They also work without the model, and show more than three pages.
- Numbers were expected to be a weakness of the meaning. They are not: 60 sheets that differ by "Exercice 12" only are all found.

## Rights

Not one page of a sister or of another family in 308 answers. Without rights, for more than half of the questions, such a page would be among the
three closest: it is the same page in another language.

## What these figures do not say

- The agent wrote the pages and the questions. No teacher, no family and no native speaker has read them.
- 24 pages for a child are few, and short. With more pages, three places are harder to reach. No real school page was tried.
- Questions without an answer still get three "perhaps": the search never says that nothing answers.

## Change them

A figure lower than `RECORDED` stops the check. The table above is from a recent processor. An older one finds 20 questions in French and 13 in
Arabic: seen on GitHub, whose computers change from one push to the next, and again here by imitating one. `RECORDED` holds these, so that the
same code is never red on one computer and green on another.
A higher one is recorded there, with its date here. Never change a question to get a better figure: add new ones.
