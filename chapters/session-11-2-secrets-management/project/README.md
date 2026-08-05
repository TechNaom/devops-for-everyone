# Project README: Vault Migration & Incident-Response Plan for infer-svc

## Files

- `incident-postmortem.md` — a real (simulated) production incident where a
  single, shared, never-rotated LLM API key turned into a 40-minute SEV-1
  affecting five services. Read this first.
- `leaked-secret-inventory.txt` — the actual ad-hoc grep output and notes
  the on-call engineer worked from during the incident, so you can see
  firsthand why "grep for the variable name and hope the assumption holds"
  was the only option available.
- `scenario.md` — the task itself, and what you already know about the
  five affected services' traffic patterns and user-facing exposure.
- `migration-worksheet.md` — the file you complete: a vault migration
  priority order, a scoping and rotation policy, and an explicit
  accounting of what you're deliberately not rushing.
- `migration-solution.md` — full reasoning and a model plan, once you've
  made a genuine attempt at the worksheet.

## How to work through it

1. Read `incident-postmortem.md` in full — pay attention to exactly which
   40 minutes were spent doing what, not just the final resolution.
2. Read `leaked-secret-inventory.txt` — notice how much of the
   investigation was the on-call engineer manually verifying assumptions
   ("I'm assuming they're all the same key," "no idea if there are other
   places this got copied") that a real inventory system would have
   answered directly.
3. Read `scenario.md` for the task and what's already known about the five
   services.
4. Fill in every `___FILL_ME___` in `migration-worksheet.md` — the
   priority table, the scoping/rotation policy table, the "what not to
   rush" table, and every direct-answer question.
5. Compare against `migration-solution.md` — it's full reasoning, not just
   a finished table, and the comparison itself (where did your reasoning
   agree or disagree, and why) is the actual learning outcome.

## Why there's no code to run in this project

This project is deliberately a **written design exercise**, not a coding
task — `audit_secrets.py` from the Core exercise already covers the
*mechanics* of detecting sprawl, computing blast radius, and flagging
rotation risk. The harder, less mechanical skill this project is built to
teach is the judgment call one level up: given a real incident and a real
set of services with different traffic patterns and different user-facing
exposure, deciding what to migrate first, how aggressively to rotate each
type of secret, and — just as importantly — what's deliberately left for
later given real operational overhead. That reasoning doesn't compile or
run; it has to be argued, which is exactly what the worksheet asks you to
do.
