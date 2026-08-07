# Solution: Deprecation Tracker

## The four functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `find_consumers_not_migrated(model_consumers, deprecation_schedule, as_of)` | list of consumer/model records | For each model whose `sunset_date` has already passed (`sunset_date <= as_of`), find consumers whose `last_called` date is after that `sunset_date`. Models still inside their notice period are skipped entirely — there's no "not migrated" verdict for a model nobody has sunset yet. |
| `find_zombie_traffic(model_consumers, deprecation_schedule, as_of)` | list of consumer/model records, plus `estimated_zombie_requests` | Reuses `find_consumers_not_migrated`, then filters to only models where `decommission_verified` is `False` — the exact bug from the vertex-analytics story. A late call on a model whose decommission WAS verified would mean something different (a stale log, a client retrying against dead infrastructure), not a live endpoint. |
| `compute_days_until_sunset(deprecation_schedule, as_of)` | list of model records | For every model whose `sunset_date` is still in the future relative to `as_of`, computes days remaining — the heads-up list a real dependency audit should run against, before anyone announces a shutdown date. |
| `run_deprecation_check(model_consumers, deprecation_schedule, as_of)` | combined report dict | Calls all three and returns `{"not_migrated": ..., "zombie_traffic": ..., "upcoming_sunsets": ...}`. |

## Sample input / output

Given this repo's `model_consumers.json` (6 consumer records across 3 models) and `deprecation_schedule.json` (3 models in different stages of deprecation), run as of `2026-06-28` — the date vertex-analytics's cleanup review actually happened:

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

- **`checkout-service`** and **`inventory-sync`** — both call `pricing-model-v2`, but both `last_called` dates (`2026-06-14`, `2026-06-13`) fall *before* the `2026-06-15` sunset date. Neither appears anywhere in the report — this is what a clean migration looks like: silence, not a log entry.
- **`revenue-forecast-dashboard`** — `last_called` is `2026-06-18`, three days after the `2026-06-15` sunset date. This is the surprise dependency from the lesson's story: nobody on the platform team knew this dashboard called `pricing-model-v2` directly for its "current pricing" widget, and the resulting 3-hour-20-minute outage is exactly what "3 day(s) past sunset" represents here.
- **`legacy-batch-pricing-job`** — `last_called` is `2026-06-26`, eleven days after sunset, at 400 calls/day. `estimated_zombie_requests` computes to `400 * 11 = 4400` — the exact zombie-traffic total from the lesson. This consumer never appears in a Slack channel or a team's mental model of "who calls this" — it only surfaces because the audit checks actual `last_called` timestamps against the sunset date, not team memory.
- **`billing-reconciler`** — calls `legacy-scoring-v1`, whose sunset date (`2026-03-15`) has also passed, but `last_called` (`2026-03-10`) is before it. `legacy-scoring-v1` also has `decommission_verified: true` — a genuinely clean retirement, included specifically to show the contrast: a model can be fully retired with real consumers in its history and produce zero findings, because migration happened before sunset and decommission was actually verified afterward.
- **`fraud-review-tool`** — calls `fraud-scoring-v1`, whose sunset date (`2026-07-20`) is still 22 days in the future relative to `2026-06-28`. It never reaches `find_consumers_not_migrated` at all, because that model is filtered out entirely (`sunset_date > as_of`) before any per-consumer check runs. `fraud-scoring-v1` instead shows up in `upcoming_sunsets` — the heads-up list a real dependency audit should run against now, while there's still time to find every consumer before anyone announces a shutdown date.

## Why this is the whole point of the exercise

The **"wrong-but-plausible" shortcut** this exercise is built to catch: *"if the announced sunset date has passed, treat the model as retired and stop checking it."*

This is exactly the vertex-analytics mistake, restated as a simplification. It collapses two claims that are not the same claim:

- **"The announced sunset date has passed"** — a fact about a calendar and a plan. It says nothing about whether serving capacity was ever actually removed.
- **"The serving endpoint has been decommissioned"** — a fact about infrastructure, which has to be independently verified, not inferred from a date having gone by.

If `deprecation_tracker.py` treated `sunset_date <= as_of` as sufficient proof a model was retired and stopped checking, it would have reported `pricing-model-v2` as fully retired the moment `2026-06-15` passed — exactly the assumption vertex-analytics's platform team made when they decommissioned "on schedule" without verifying the load balancer target group had actually been torn down. The `legacy-batch-pricing-job` would have kept calling a "retired" model for eleven more days with nobody the wiser, because nobody was still checking.

`decommission_verified` is the field that keeps the two claims separate on purpose. `find_zombie_traffic` only fires when a model is BOTH past its sunset date AND unverified — which is precisely the condition that makes a late call suspicious in the specific way that matters (a live, reachable endpoint still serving real traffic) rather than in a boring way (a stale log entry, or a client retrying against infrastructure that's genuinely gone, which is what a late call against `legacy-scoring-v1`, had one existed, would actually mean).

The other wrong-but-plausible shortcut worth naming: **"if a model has any consumers at all past its sunset date, treat that as zombie traffic."** This is closer but still wrong — it would flag a hypothetical late caller against a model with `decommission_verified: true` as zombie traffic, when the more likely explanation there is a stale log or a client retrying against dead infrastructure that can't actually be serving anything. `legacy-scoring-v1` in this dataset doesn't have a post-sunset consumer to demonstrate this directly, but the distinction still matters: verification status changes what a late timestamp *means*, not just whether it gets reported.

## Verifying this script and its data

```
python -m py_compile deprecation_tracker.py
python deprecation_tracker.py model_consumers.json deprecation_schedule.json 2026-06-28
python -c "import json; json.load(open('model_consumers.json')); json.load(open('deprecation_schedule.json'))"
```

All three commands were run against this solution with no errors.
