# Project README: A Game Day for `answer-svc`'s Heavier Rollback Path

## Files

- `scenario.md` — the `answer-svc` platform, its architecture, its
  existing (generic, gap-ridden) on-call setup, and the "12-minute
  rollback" incident it already lived through once. Read this first.
- `gameday-worksheet.md` — the file you complete: design the game-day
  experiment itself (Part 1), what to observe and what success means
  (Part 2), and the runbook update the game day should produce (Part 3).
- `gameday-solution.md` — full reasoning and a model plan, once you've
  made a genuine attempt at the worksheet.

## How to work through it

1. Read `scenario.md` in full — pay close attention to what's currently
   missing (no model-registry dashboard panel, a generic runbook with no
   duration estimate, no warm standby) since a good game day plan should
   specifically target those known gaps.
2. Fill in every `___FILL_ME___` in `gameday-worksheet.md`.
3. Compare against `gameday-solution.md` — it's full reasoning, not just a
   checklist, and the comparison itself (where did your reasoning agree or
   disagree, and why) is the actual learning outcome.

## Why this project matters

Writing an incident-response quality report that checks a timeline against
policy after the fact — the Core exercise — is real, valuable work. This
project asks for something harder: designing the experiment that finds the
same category of gap *before* an incident forces the discovery, specifically
for a mitigation path that doesn't behave like the generic web-service
playbook everyone already knows. Getting the experiment's controls right
(a real blast radius, a real rollback plan for the experiment itself, a
staging run first, real human authority to abort) is what separates a
professional game day from either an overcautious tabletop exercise that
never touches anything real, or a reckless production experiment that's
just an outage with extra steps. Turning what the game day reveals into a
concrete runbook update — including the genuinely hard trade-off of
whether to spend ongoing GPU budget on a warm standby — is the
architect-level judgment this project is built to teach.
