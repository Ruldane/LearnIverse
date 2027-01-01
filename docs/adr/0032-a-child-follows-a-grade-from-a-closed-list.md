# 0032: A child follows a grade from a closed list

- Date: 2027-01-01
- State: Accepted
- Ticket: T09-c

## Context

The blueprint wants the program to be confirmed, not guessed from a country, and lets a person say that they do not know
([s09](../../references/blueprint/v1/s09.md)). We have read four texts, and each names its own grades.

## Options

1. A free text. It could hold the name of a school or a sentence about a child, and risk R2 is open.
2. A country, then an age, and the program is computed. A child in Montreal can follow the French program: it would be wrong in silence.
3. A list of grades, each written as in a text that somebody opened, plus "I don't know" and "another one, not in this list".

## Decision

- Option 3. The list is `modules/curriculum/content/grades.json`. A grade names its source, and a source that nobody read stops the process.
- The answer is in `learn.followed_programs`, owned by `learners`: one row for a child and a subject, today mathematics only. It holds the code
  of a grade, the day and a version. The module `learners` does not know the grades: the route asks `curriculum` whether a code exists.
- No answer, `unknown` and `not_listed` are three different things. None of them closes a lesson.
- Adults of the family only, by the policy of the database, like a brief ([ADR 0013](0013-a-brief-is-closed-choices.md)). It is a route and not
  an action: an application does not need the grade of a child.
- The day is kept because a grade is true for one school year. The page shows it. It does not change the grade alone.
- Nothing is guessed from the language of the page or from the place of the computer.

## Consequences

- The lesson does not read it. Today it only serves the page, and the page says so.
- "We noted no passage for CM2" is about our notes. It does not say that the program is silent.
- A family of a grade before CE1 in France has to answer "another one": the program of cycle 2 could not be opened.
- A grade that is removed from the list stays written in the rows. The page then asks to choose again.

## Rollback

Go back to the previous commit. The table stays and is not read. A backup holds it until the backup itself expires.

## Revisit when

A lesson depends on the program, a second subject has texts, or a child follows two programs.
