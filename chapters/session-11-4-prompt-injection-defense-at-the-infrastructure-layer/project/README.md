# Project README: The Complete Infrastructure-Layer Defense Policy for AgentOps

## Files

- `scenario.md` — the `AgentOps` setup and its four real incidents, none of
  which the live infra policy actually caught quickly. Read this first.
- `incident_history.json` — full detail on all four incidents: what
  happened, which infra control was missing, how long it took to detect,
  and how it was actually caught.
- `current_infra_policy.json` — the ordinary, essentially-unconfigured infra
  policy that was actually running during all four incidents, including its
  own honest `known_gaps` list.
- `policy-worksheet.md` — the file you complete: a control, configuration,
  and severity tier for each incident (Part 1), general rules that
  generalize past these four incidents (Part 2), and how this policy
  relates to the application layer (Part 3).
- `policy-solution.md` — full reasoning and a model policy, once you've made
  a genuine attempt at the worksheet.

## How to work through it

1. Read `scenario.md` in full.
2. Read `incident_history.json` and `current_infra_policy.json` closely —
   notice that in every incident, the injection succeeded completely at the
   model layer, and every traditional golden signal stayed normal the whole
   time. The only thing that would have changed the outcome is an
   infrastructure boundary.
3. Fill in every `___FILL_ME___` in `policy-worksheet.md` — Parts 1 through
   3.
4. Compare against `policy-solution.md` — it's full reasoning, not just a
   table of answers, and the comparison itself (where did your reasoning
   agree or disagree, and why) is the actual learning outcome.

## Why this project matters

A team that reads Session 11.4's lesson and agrees that infra should bound
blast radius, but never turns that into an actual tool-provisioning process,
an actual egress allowlist, actual rate limits, and an actual sandboxing
decision, hasn't closed the gap the lesson describes — they've just renamed
it. Writing three checks against a clean trace is Core-path knowledge.
Deciding what a company-wide default tool-provisioning template should grant
by default (not much), what egress and rate-limit configuration survives
contact with real agents doing real work without breaking them, and how to
treat a control — like sandboxing and anomaly detection — that doesn't
reduce cleanly to a single threshold, is the architect-level judgment this
project is built to teach.
