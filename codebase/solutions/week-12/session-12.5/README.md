# Solution: Deprecation Tracker

## The four functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `find_consumers_not_migrated(model_consumers, deprecation_schedule, as_of)` | list of consumer/model records | For each model whose `sunset_date` has already passed (`sunset_date <= as_of`), find consumers whose `last_called` date is after that `sunset_date`. Models still inside their notice period are skipped entirely. |
| `find_zombie_traffic(model_consumers, deprecation_schedule, as_of)` | list of consumer/model records, plus `estimated_zombie_requests` | Reuses `find_consumers_not_migrated`, then filters to only models where `decommission_verified` is `False` — the exact bug from the vertex-analytics story. |
| `compute_days_until_sunset(deprecation_schedule, as_of)` | list of model records | For every model whose `sunset_date` is still in the future relative to `as_of`, computes days remaining — the heads-up list a real dependency audit should run against before anyone announces a shutdown date. |
| `run_deprecation_check(model_consumers, deprecation_schedule, as_of)` | combined report dict | Calls all three and returns `{"not_migrated": ..., "zombie_traffic": ..., "upcoming_sunsets": ...}`. |

## Sample input / output

Given this repo's `model_consumers.json` (6 consumer records across 3
models) and `deprecation_schedule.json` (3 models), run as of
`2026-06-28`:

```
$ python -m py_compile deprecation_tracker.py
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

Both commands were run against this solution to produce the output above verbatim.

## Why each consumer lands where it does

- **`checkout-service`** and **`inventory-sync`** — call `pricing-model-v2`
  before its sunset date. Neither appears in the report — a clean
  migration looks like silence, not a log entry.
- **`revenue-forecast-dashboard`** — calls 3 days after sunset. This is
  the surprise dependency from the lesson: nobody on the platform team
  knew this dashboard called `pricing-model-v2` directly, and the
  resulting outage lasted 3 hours 20 minutes.
- **`legacy-batch-pricing-job`** — calls 11 days after sunset, at 400
  calls/day. `estimated_zombie_requests` computes to `400 * 11 = 4400` —
  the exact zombie-traffic total from the lesson.
- **`billing-reconciler`** — calls `legacy-scoring-v1` before its sunset
  date, and that model's decommission was verified. Zero findings — a
  genuinely clean retirement.
- **`fraud-review-tool`** — calls `fraud-scoring-v1`, which hasn't sunset
  yet (22 days out relative to `as_of`), so it's filtered out before any
  per-consumer check runs and only shows up in `upcoming_sunsets`.

## The wrong-but-plausible shortcut this exercise is built to catch

*"If the announced sunset date has passed, treat the model as retired and
stop checking it."*

This is the vertex-analytics mistake, restated as a simplification. It
collapses two different claims into one: "the sunset date has passed" (a
fact about a calendar) is not the same claim as "the serving endpoint has
been decommissioned" (a fact about infrastructure that has to be
independently verified). `decommission_verified` exists specifically to
keep those two claims apart — a model can be well past its announced
sunset date and still be fully reachable, which is exactly what let
`legacy-batch-pricing-job` keep hitting `pricing-model-v2` for 11 more
days after everyone believed it was gone.

## Verifying this script and its data

```
python -m py_compile deprecation_tracker.py
python deprecation_tracker.py model_consumers.json deprecation_schedule.json 2026-06-28
python -c "import json; json.load(open('model_consumers.json')); json.load(open('deprecation_schedule.json'))"
```

All three commands were run against this solution with no errors.

## Full reasoning

See [`chapters/session-12-5-model-retirement-and-deprecation/exercises/solution/README.md`](../../../../chapters/session-12-5-model-retirement-and-deprecation/exercises/solution/README.md)
for the complete walkthrough, including the second wrong-but-plausible
shortcut ("any late call is zombie traffic, verified or not").
