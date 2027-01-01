# 0034: A local model, chosen by measure, gives the meaning of a page

- Date: 2027-01-01
- State: Accepted
- Ticket: [T10-b](../tickets/T10/T10-b.md)

## Context

The search by words does not find "Dividing a tart between friends" in an exercise about a cake cut into eight parts. A model can give each
text a list of numbers, close for two texts that say the same thing. The pages are those of a child, so they stay on the computer, and no
paid service is used (stated). The plan names `multilingual-e5-small` as a start, and asks to compare.

## What was measured

24 invented pages of school, in English, French, Spanish and Arabic, and for each one a question that says it with other words. The agent
wrote them, and no teacher or native speaker has read them. On this computer, two threads, without network. "First three" is the number of
questions, out of 24, whose page is among the first three in the same language.

| Model | License | File | English | French | Spanish | Arabic | Memory | 270 tokens |
|---|---|---|---|---|---|---|---|---|
| multilingual-e5-small | MIT | 118 MB | 19 | 14 | 18 | 18 | 0.6 GB | 31 ms |
| multilingual-e5-base | MIT | 279 MB | 19 | 18 | 16 | 18 | 0.8 GB | 87 ms |
| granite-embedding-107m-multilingual | Apache 2.0 | 428 MB | 18 | 14 | 19 | 17 | 1.1 GB | 43 ms |
| paraphrase-multilingual-MiniLM-L12-v2 | Apache 2.0 | 118 MB | 19 | 15 | 17 | 18 | 0.6 GB | 31 ms |
| **snowflake-arctic-embed-m-v2.0**, 256 numbers | Apache 2.0 | 311 MB | **24** | **21** | **20** | **14** | 0.8 GB | 118 ms |
| The same in half precision | Apache 2.0 | 613 MB | 24 | 23 | 21 | 14 | 1.4 GB | 309 ms |

Two more results decide how the search may speak:

- **No model knows that nothing answers.** A question about a swimming pool gets a best page with a note as high as a right one, in every
  model. In the best case, one right page in four was above all the wrong ones.
- **Small passages find better.** With four subjects on a page, passages of 40 tokens put the right page in the first three 68 times out of
  100, passages of 80 tokens 62 times, whole pages 55 times.

## Options

1. Words only. Nothing to run, and it never finds another way to say a thing.
2. The model of the plan. The smallest, and the weakest in French, which is the first language of the demo.
3. The Snowflake model, in the version made of small whole numbers, 256 numbers for each passage.
4. A provider on the Internet. Certainly better, but the pages of a child leave the computer, and it has a price.

## Decision

Option 3.

- It runs in `apps/encoder`, a process like the extractor: its own image, no secret, no database, no way out. The backend gets no
  library of models.
- The files are named in `infra/models.lock.json` with their version, size and digest. The build of the image takes them and stops if one
  byte changed. Nothing is downloaded after that.
- The encoder counts the tokens, so it cuts the pages: lines together up to 64 tokens, never more than one page, without repeating lines.
  The plan says 180 to 320 tokens: the measure above says otherwise. Of a page with more than 200 passages,
  the first 200 are read (refused before [T10-c](../tickets/T10/T10-c.md)).
- Each answer names the space of the numbers: model, version, precision, size. What is kept later is kept with that name.
- It answers as soon as it has the numbers, one passage after the other, so a question passes between two passages of a page.
- ONNX Runtime, the library that runs the model, sends reports of use to Microsoft unless `ORT_DISABLE_TELEMETRY` is set before it starts.
  The encoder sets it in its own code, and has no way out besides.
- **What it finds is a proposal.** A page that shows it has to say "perhaps", after what was found by words, and never "here is the answer".

## Consequences

Arabic is weaker than with the model of the plan (14 against 18). A family who writes in Arabic gets less, and risk R9 stays open.
The numbers of two kinds of processor differ a little: 0.986 at worst on ten texts, measured by imitating an older one. A database can move
to another computer.
On this computer, without network: a question takes 14 ms, and about 50 ms when a page is being read. A page of 120 lines takes 0.7 s.
The process keeps about 1 GB of memory. The limit of its container, in T10-c, has to be 1.5 GB or more.
The first build takes 330 MB from huggingface.co. If that site is down, an image that was never built cannot be built.
Failure path: when the encoder is down, the search by words goes on and says that it is the only one.
Rollback: previous commit. Nothing is written yet.

## Revisit when

A qualified person writes questions for one language and fewer than 18 of 24 pages are found. Or a family works in Arabic, or in a language
that is not measured here. Or a smaller model reaches the same numbers.
