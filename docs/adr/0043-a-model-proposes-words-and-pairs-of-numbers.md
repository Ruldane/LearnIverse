# 0043: A model proposes words and pairs of numbers, and code makes the lesson

- Date: 2027-01-01
- State: Accepted
- Ticket: [T12-a](../tickets/T12/T12-a.md)

## Context

A model is going to write lessons for children. It can be wrong, and it says it well. The first lesson is exact for two reasons: code judges each answer,
and the order of the right sides makes guessing fail ([ADR 0019](0019-the-place-in-a-lesson-is-computed.md)). Both must stay true.

## Options

1. The model writes whole questions, with their answer. The most freedom. A wrong answer then corrects a child who is right.
2. The model writes questions and code finds the answer. But a sentence that asks for the shortest piece turns every answer around, and code cannot see it.
3. The model gives the explanations and pairs of numbers. Code writes the questions, puts each pair in order, and judges.

## Decision

Option 3.

- **A question is a pair of numbers.** Its sentence is ours, already written and translated. Code puts the bigger part on the side where the first lesson
  has it, so a button pressed without thinking fails in the same way, whatever the pairs.
- **A text holds no digit.** Numbers are in their own fields, where code checks them. The solved example is a pair too, and its sentence is ours.
- **An explanation that names both numbers of a question is refused**, in words too. It may only describe the drawing: it is refused anyway, because code
  cannot tell, and another sentence costs little.
- **Each explanation names its evidence** by a handle that we gave. Code checks that the handle exists, not that the passage says it.
- **Everything that is wrong is said at once**, by place and by kind, never with the words of the model. They could be made to speak to the next call.

## Consequences

Checked does not mean true. A sentence can be false with the right shape, so a person reads a draft before a child does (T12-e).
Lessons look like each other: only the explanations and the numbers change. Stories come with a way to check them (T15).
One skill only. Another one needs its own shape, its own judge, and its own way to make guessing fail.
Failure path: a draft that is refused twice is not used, and the written lesson is still there.

## Revisit when

A second skill is taught, or persons who read the drafts refuse many sentences for the same reason.
