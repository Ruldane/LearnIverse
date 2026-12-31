---
name: interaction-design
description: Use when creating or changing a Learniverse screen, learning universe, activity block, teacher builder or worksheet layout, or when two learner experiences look alike.
---

# Interaction design

Two experiences are different when the spatial organization, the main gesture, the navigation and the progress marker
differ. Changing colors or a background is a theme, not an experience.

## Inputs

The ticket, blueprint card `s15`, the age and constraints of the learner, real long content in two languages.
Read one installed visual design skill (`frontend-design` or `impeccable`) for craft. This skill wins on conflicts.

## Steps

1. Write what the learner does in the first ten seconds, without reading if they are four years old.
2. Sketch two structures that differ in layout and gesture. Reject the one that looks like a dashboard with cards.
3. Pick one and list its states: empty, loading, uncertain, wrong answer, paused, offline, access revoked.
4. Keep four actions reachable everywhere: leave, explain differently, report a problem, resume.
5. Provide each gesture by keyboard, by touch with targets of 48 px or more, and on paper. A drag always has a
   select then place alternative.
6. Check 360, 768 and 1440 px, zoom 200 percent, reduced motion, right to left, grayscale print.
7. Capture each state with synthetic data and compare with the previous reference.

## Output

The two structures with the reason for the choice, the state list, reference captures, component tests by role and
label, and a card in `docs/design/`.

## Failure scenario

The new universe passes every test but its screenshot in grayscale is indistinguishable from another one. It fails the
visual acceptance: return to step 2.
