# Project README: corvus-desk's Autoscaling Policy

## Files

- `scenario.md` — the setup: corvus-desk shares halcyon-retail's exact
  architectural shape (LLM inference behind an autoscaled deployment),
  and needs a deliberate autoscaling and pre-warming policy before
  Session 13.3's Build Day implements it. Read this first.
- `autoscaling-policy-worksheet.md` — the file you complete: identifying
  the real bottleneck (Part 1), thresholds and alerting (Part 2),
  pre-warming for known events (Part 3), and making the policy
  reproducible rather than a runbook step (Part 4).
- `autoscaling-policy-solution.md` — a full worked policy for
  corvus-desk, as a model, not a copy-paste answer.

## The core tension this project is built around

The Core exercise's `incident_classifier.py` checks whether a *written
analysis* of halcyon-retail's incident correctly separates root cause
from trigger from contributing factor. This project asks you to *apply*
that analysis before your own system fails the same way — a much harder
and more valuable skill than analyzing an incident after the fact.

## How to work through it

1. Read `scenario.md` in full.
2. Fill in every `___FILL_ME___` in `autoscaling-policy-worksheet.md`.
3. Compare against `autoscaling-policy-solution.md` — full reasoning, not
   just a config snippet.
4. Carry this policy into Session 13.3's Build Day — M1's acceptance
   criteria there assumes an autoscaling decision has already been made
   deliberately, not left as a default.
