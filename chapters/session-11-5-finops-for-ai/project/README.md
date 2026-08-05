# Project README: A Showback-to-Chargeback Rollout for `ml-shared-gpu`

## Files

- `scenario.md` — the `ml-shared-gpu` cluster, its current attribution
  gaps (a partially-optional team label, no feature label, 30% of jobs
  unlabeled), and the $18,000 unexplained spike that started this project.
  Read this first.
- `rollout-worksheet.md` — the file you complete: fix attribution first
  (Part 1), design the showback phase (Part 2), and define the chargeback
  transition (Part 3).
- `rollout-solution.md` — full reasoning and a model plan, once you've
  made a genuine attempt at the worksheet.

## How to work through it

1. Read `scenario.md` in full — pay close attention to what's currently
   missing (mandatory labels, a feature dimension, per-job billing
   granularity) and how differently the six teams' usage patterns actually
   look, since a good rollout plan has to account for both.
2. Fill in every `___FILL_ME___` in `rollout-worksheet.md`.
3. Compare against `rollout-solution.md` — it's full reasoning, not just a
   checklist, and the comparison itself (where did your reasoning agree or
   disagree, and why) is the actual learning outcome.

## Why this project matters

Writing a token-cost attribution report against clean, complete usage
data — the Core exercise — is real, valuable work. This project asks for
something harder: designing the rollout that gets an organization from
incomplete, partially unattributable usage data to a chargeback model six
teams, with genuinely different usage patterns and risk tolerances,
actually trust enough to be billed against. Getting the sequencing right
(fix attribution completeness first, build trust through a real showback
phase, only move to chargeback against disclosed and met criteria) is
what separates a rollout that survives its first disputed charge from one
that turns chargeback into a recurring trust problem instead of the cost
optimization it's supposed to be. This is the direct groundwork for
Session 11.6's cost-attribution dashboard build.
