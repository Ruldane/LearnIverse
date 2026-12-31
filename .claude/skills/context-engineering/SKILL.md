---
name: context-engineering
description: Use when changing what enters a Learniverse model call, such as retrieved passages, learner memory, briefs, history, tool schemas, token budgets, compression or prompt caching.
---

# Context engineering

Every token must be allowed, relevant and counted, in that order.

## Inputs

The ticket, blueprint cards `s12` (retrieval, context compiler) and `s21a` (briefs), and the evaluation cases of
the touched language and subject.

## Steps

1. List each block of the context with its owner, its trust level, its token ceiling and why the answer needs it.
2. Prove that rights are filtered before ranking, truncation, caching and logging.
3. Keep rules and restrictions fixed. When over budget, remove duplicates, then optional examples, then old turns,
   then narrow passages, then split the lesson. If it still does not fit, ask a question.
4. Give each specialist only its projection. The public researcher receives a skill and a jurisdiction, never a name,
   a note or a transcript.
5. Put stable rules first for prefix caching. A cache key holds scope, rights version, source versions, teacher,
   model, schema and language.
6. Test an ablation: run the case with and without the block. A block that changes nothing is removed.
7. Test a contradiction, a revoked document, and a 100 page document with the same useful passages as a 10 page one.

## Output

The token table before and after, the ablation result, the amplification ratio (tokens sent by all agents divided
by useful tokens), and an updated `docs/ai/context.md`.

## Failure scenario

Recall drops after adding a rights filter and someone proposes widening access to refill the top results. Access is
never the tuning knob: oversample inside the authorized set or use exact search.
