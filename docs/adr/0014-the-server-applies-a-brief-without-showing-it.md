# 0014: The server applies a brief without showing it

- Date: 2026-12-31
- State: Accepted
- Ticket: T04-b

## Context

An adult says where a lesson starts for a child ([ADR 0013](0013-a-brief-is-closed-choices.md)). The session of the child
cannot read it, but it is the session that receives the first activity. No model is connected.

## Options

1. Open the rules of `learn.briefs` to the child it is about. The page or an assistant could then show the answer one day.
2. Copy the choice next to the profile when the adult writes it. Two places to keep equal, and an erasure to repeat.
3. One function of PostgreSQL that takes a subject and returns where the child of the session starts.

## Decision

- Option 3, `learn.starting_pace(subject)`. It runs with the role that owns the tables. Two rules let that role read the
  brief of the child of the session, and nothing else. The function takes no child as argument, so nobody can ask for another.
- The code of the module `lessons` turns the pace into one of three written problems. Without an answer, the middle one.
- The action `first_activity_get` returns the statement only. Not the name of the activity, the reason or the solution.
- It needs its own right, `lesson:read`. An application that was allowed to read a nickname does not receive a lesson
  without a new sign-in.
- The texts are files of the module, one for each language. A missing text stops the process when it starts.

## Consequences

- Failure: with the database stopped, the page says that the problem cannot be shown. It never shows a default one, that
  would look like the choice of the adult.
- Limit: this repository is public. Somebody who reads it can tell from the problem which choice led to it. The rule protects
  a child from reading a label, not from an investigation. The page of the adult says that the child receives the problem.
- The problems were written by an agent, from the two examples of the plan. No teacher has read them (risk R4), and they
  claim no official program.
- An application connected before this change must sign in again to see the new tool.
- Rollback: go back to the previous commit. Migration 0008 adds one function and two rules that the previous release does not
  use. It was started on the new schema.

## Revisit when

A session keeps its own state (T06): it will then record the activity that it started with, and a change of the adult will
apply to the next session only.
