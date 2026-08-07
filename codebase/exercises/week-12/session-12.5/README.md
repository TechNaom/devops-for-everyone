# Exercise: Deprecation Tracker

**Session:** 12.5 — Model Retirement & Deprecation
**Format:** Self-paced, stdlib-only Python — no real registry or log pipeline needed.

## The idea

This chapter's whole point is that a model's announced sunset date and its
actual, verified decommission are two different claims — and vertex-analytics
found that out the hard way when `pricing-model-v2` kept serving real
traffic for 11 days after its "shutdown." This exercise builds the check
that would have caught it: given `model_consumers.json` — a dependency
audit derived from access logs — and `deprecation_schedule.json` —
vertex-analytics's deprecation schedule, including whether each
decommission was actually verified — flag every consumer still calling a
model past its sunset date, and specifically call out which of those
calls are genuine zombie traffic.

The subtle part, on purpose: two models in the schedule (`pricing-model-v2`
and `legacy-scoring-v1`) both have sunset dates in the past, but only one
of them has late-calling consumers, and even a model with late consumers
would mean something different depending on whether `decommission_verified`
is `true` or `false`. Get that distinction wrong — treating "sunset date
passed" as "safe to stop checking" — and you'll silently miss exactly the
kind of live, reachable "retired" endpoint that caused the incident.

## Files

- `model_consumers.json` — 6 consumer records across 3 models, each with a
  `consumer_name`, `model_id`, `calls_per_day`, and `last_called` timestamp.
- `deprecation_schedule.json` — 3 models being deprecated, each with a
  `deprecation_announced_date`, `sunset_date`, `migration_target`, and
  `decommission_verified` (whether serving capacity was actually confirmed
  torn down).
- `deprecation_tracker.py` — the script you'll complete. It loads both JSON
  files, runs the checks, and prints a full report. Four `TODO` functions
  are left for you to fill in; loading, reporting, and the CLI entry point
  are done for you.

## Your task

Open `deprecation_tracker.py` and complete the four `TODO` functions:

1. `find_consumers_not_migrated(model_consumers, deprecation_schedule, as_of)`
   — for models already past their sunset date, find consumers whose
   `last_called` is after that sunset date.
2. `find_zombie_traffic(model_consumers, deprecation_schedule, as_of)` —
   the same consumers, filtered to models where `decommission_verified` is
   `False` — the exact bug from the vertex-analytics story.
3. `compute_days_until_sunset(deprecation_schedule, as_of)` — a heads-up
   list of models still inside their notice period.
4. `run_deprecation_check(model_consumers, deprecation_schedule, as_of)` —
   combine all three into one report dict.

Once all four are implemented, running:

```
python deprecation_tracker.py model_consumers.json deprecation_schedule.json 2026-06-28
```

should print consumers not migrated, zombie traffic, upcoming sunsets, and
a verdict.

## Sample output (from the reference solution)

```
$ python deprecation_tracker.py model_consumers.json deprecation_schedule.json 2026-06-28
Deprecation check as of: 2026-06-28

Consumers still calling a model past its sunset date (2):
========================================================================
  revenue-forecast-dashboard   -> pricing-model-v2   last_called=2026-06-18T08:05:00 sunset=2026-06-15 (3 day(s) past sunset) migrate to: pricing-model-v3
  legacy-batch-pricing-job     -> pricing-model-v2   last_called=2026-06-26T03:00:00 sunset=2026-06-15 (11 day(s) past sunset) migrate to: pricing-model-v3

Zombie traffic -- decommission never verified (2):
========================================================================
  revenue-forecast-dashboard   -> pricing-model-v2   ~2550 request(s) since sunset (3 day(s))
  legacy-batch-pricing-job     -> pricing-model-v2   ~4400 request(s) since sunset (11 day(s))

Upcoming sunsets -- still inside notice period (1):
========================================================================
  fraud-scoring-v1   sunsets 2026-07-20 (22 day(s) away) -> migrate to: fraud-scoring-v2

Verdict
========================================================================
ACTION REQUIRED: zombie traffic detected on an unverified decommission.
The endpoint is very likely still live. Verify and tear down serving
capacity, then re-run this check.
```

Notice what this output proves, concretely:

- **`legacy-batch-pricing-job` racks up an estimated 4,400 zombie
  requests** — 400 calls/day for 11 days, the exact numbers from the
  lesson's story — because `pricing-model-v2`'s decommission was never
  verified, meaning the serving capacity almost certainly never came down.
- **`billing-reconciler` never appears anywhere in the report**, even
  though it called `legacy-scoring-v1`, a model whose sunset date has also
  passed — because its `last_called` date is before that model's sunset,
  and the retirement was clean.
- **`fraud-review-tool` never gets checked against sunset logic at all** —
  its model, `fraud-scoring-v1`, hasn't sunset yet, so it only shows up in
  the upcoming-sunsets heads-up list.

That's the whole point of this exercise: a check that just asks "has the
sunset date passed" and stops there would have declared `pricing-model-v2`
retired and clean the moment `2026-06-15` came and went — exactly the
assumption that let zombie traffic run for 11 days undetected.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-12/session-12.5/`](../../solutions/week-12/session-12.5/)
— run the reference `deprecation_tracker.py` against the same input files
and confirm your output matches exactly, line for line.

## Verifying it actually runs

```
python -m py_compile deprecation_tracker.py
python deprecation_tracker.py model_consumers.json deprecation_schedule.json 2026-06-28
```

The first command should produce no output (syntactically valid). The
second should print the full report above, once your four `TODO`s are
implemented — no stack traces.
