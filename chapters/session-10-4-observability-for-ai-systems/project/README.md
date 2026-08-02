# Project README: The Complete AI-Specific Observability Dashboard and Alerting Policy

## Files

- `scenario.md` — the `support-copilot` setup and its four real incidents,
  none of which the live monitoring config actually caught quickly. Read
  this first.
- `incident_history.json` — full detail on all four incidents: what
  happened, how long it took to detect, how it was actually caught, and
  what every traditional signal looked like during the incident.
- `current_monitoring_config.json` — the ordinary golden-signals alerting
  config that was actually running during all four incidents, including its
  own honest `known_gaps` list.
- `policy-worksheet.md` — the file you complete: a signal and severity tier
  for each incident (Part 1), general rules that generalize past these four
  incidents (Part 2), and INC-4's hardest lesson about monitoring the
  monitor itself (Part 3).
- `policy-solution.md` — full reasoning and a model policy, once you've made
  a genuine attempt at the worksheet.

## How to work through it

1. Read `scenario.md` in full.
2. Read `incident_history.json` and `current_monitoring_config.json` closely
   — notice that every incident's "during the incident" section shows every
   traditional golden signal reading normal, the whole time.
3. Fill in every `___FILL_ME___` in `policy-worksheet.md` — Parts 1 through
   3.
4. Compare against `policy-solution.md` — it's full reasoning, not just a
   table of answers, and the comparison itself (where did your reasoning
   agree or disagree, and why) is the actual learning outcome.

## Why this project matters

A team that reads Session 10.4's lesson and nods along, but never turns
"cost can spike invisibly" and "a proxy signal can be silently broken" into
an actual dashboard with actual thresholds and actual page-vs-review
decisions, hasn't actually closed the gap the lesson describes — they've
just renamed it. Writing three anomaly detectors against a clean dataset is
Core-path knowledge. Deciding what threshold is loose enough to survive
contact with real week-to-week noise without getting muted, deciding which
categories of anomaly deserve to wake someone up at 2 AM and which belong in
a daily review, and reckoning honestly with the fact that a monitoring
signal can go quietly, invisibly broken in a way that looks identical to
"everything's fine" — that's the architect-level judgment this project is
built to teach, and it's exactly the judgment INC-4 is designed to force.
