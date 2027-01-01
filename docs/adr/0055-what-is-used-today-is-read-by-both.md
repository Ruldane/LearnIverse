# 0055: What is used today is read by the child and by the adult, with the reason for the adult only

- Date: 2027-01-01
- State: Accepted
- Ticket: T13-e

## Context

The blueprint wants a view "what my teacher uses today" for the child and for the adult ([s21a](../../references/blueprint/v1/s21a.md)). What decides is now spread:
what an adult wrote, whether it still counts, days far enough apart, a lesson that stopped, a lesson that was accepted. An adult who wrote "a challenge" and sees
strips cannot know why. A child reads nothing at all about it. But a reason can sound like a label ([ADR 0013](0013-a-brief-is-closed-choices.md)).
The answers to the problem ([ADR 0054](0054-a-problem-is-a-few-questions-that-code-judges.md)) were read by the child only.

## Options

1. A page that explains the rules in general. It is always right, and never says what happens for this child today.
2. The same text for both. Simple, and the child would read what an adult wrote about them.
3. One computation, two readings: the result for both, what decided for the adult only.

## Decision

- Option 3. `Starts` is the only place that decides. `lesson_start` opens a lesson from it, and both readings ask it too. So a page cannot announce something
  else than what starts.
- An adult reads the problem, the start of the next lesson, and for each one what decided: what is written, lessons found again, a lesson that stopped, an accepted lesson,
  or nothing. This is a route of the page, `GET .../profiles/{profile_id}/today`. No application receives the reason.
- A child reads how the next lesson starts, whether one is open, and from which day to do it again. The page then says what counts in general, always with the same words, and to ask
  the adults. It is a new action, `today_get`, so an assistant reads the same. It gives no reason, not even a code.
- An adult of the family reads the last five runs of the problem: the question, what was answered, with the help or not, right or not. Same rules as for a lesson
  ([ADR 0023](0023-an-adult-reads-facts-and-the-child-knows.md)): migration 0034 adds a rule for reading, each query names the child, and the child is told before they answer, on the page and
  in the text of `problem_get`.
- A change that the facts suggest is not here. It is a ticket of its own, T13-f: reading comes before proposing.

## Consequences

- A child who reads this public repository can tell from "pizzas" that an adult asked for a challenge, or that they found the last lessons. This was already so with the lesson itself.
- The page of a child says for the first time that the adults of the family can choose where a lesson starts. It says so to every child, so it tells nothing about one of them.
- Answers given before this change are shown too, although the page did not say it then. Every account is fictional today. With real families, it would have to start with new answers.
- A run with a question that this release does not know is left out, and not shown with a hole.
- Failure: with the database stopped, each part says that it cannot be shown. The lesson can still be opened.

## Rollback

Go back to the previous commit. It never asks as an adult for these answers. To remove the reading from the base too, a new migration drops the rule `read_by_an_adult`.

## Revisit when

T13-f proposes a change, or a family finds that a reason hurts.
