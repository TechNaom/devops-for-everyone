# Reference Solution: `cost_attribution_dashboard.py`

**Session 11.6 — Week 11 Lab: Mini Build Day**

Fully implemented, run and verified. This is the worked reference for the exercise in
[`codebase/exercises/week-11/session-11.6/`](../../../exercises/week-11/session-11.6/).

## What this is

One small, end-to-end simulation of Week 11's whole concept chain, in one runnable tool:

- **`cluster_usage_log.json`** — a simulated structured log of 22 GPU usage records from a shared
  cluster, split across three teams (`search-relevance`, `recommendations`, `platform-ml`) plus 4
  additional records with `"team": null` — usage that happened, cost real money, and was never
  tagged with an owning team (11.5's central "who spent this?" problem). Each entry carries
  `gpu_hours`, `gpu_cost_usd`, `input_tokens`/`output_tokens`, `token_cost_usd`, a full `cost_usd`,
  and a `service` name, so cost can be broken down within a team as well as across teams.
- **`team_budgets.json`** — each of the three known teams' `monthly_budget_usd`, plus an
  `unattributed_warn_threshold_pct` of `5.0`.
- **`cost_attribution_dashboard.py`** — computes a per-team, per-service cost breakdown
  (`compute_team_totals`), a budget-consumed check for every known team
  (`compute_budget_status`), and a sized, flagged report of unattributed usage
  (`flag_unattributed_usage`) — then writes the full computed report to
  `cost_attribution_report.json`.

No real cloud billing API, no real GPU scheduler, no real usage-metering agent anywhere —
everything here is stdlib-only Python reasoning over two JSON files, the same constraint every
other exercise in this repo runs under.

## Running it

```
python cost_attribution_dashboard.py cluster_usage_log.json team_budgets.json
```

This writes the full computed report to `cost_attribution_report.json` by default (pass
`--report-out` to choose a different destination).

## Verified output

Actually run against this solution; output below is real, not hand-written.

```
python cost_attribution_dashboard.py cluster_usage_log.json team_budgets.json
```

```
Cost-Attribution Dashboard
===========================
Period: August 2026 (partial, days 1-5)

Per-team spend and budget status:
  search-relevance
    total_cost_usd=$12.24  budget_usd=$50.00
    consumed=24.5%  status=OK
    gpu_hours=6.00  requests=6
      - query-embedding-service: $8.45 (69.0% of team spend, 3.60 GPU-hrs)
      - reranker-service: $3.79 (30.9% of team spend, 2.40 GPU-hrs)
  recommendations
    total_cost_usd=$234.66  budget_usd=$150.00
    consumed=156.4%  status=OVER BUDGET
    gpu_hours=69.95  requests=8
      - realtime-ranker: $7.51 (3.2% of team spend, 4.95 GPU-hrs)
      - candidate-generation-batch: $227.15 (96.8% of team spend, 65.00 GPU-hrs)
  platform-ml
    total_cost_usd=$14.55  budget_usd=$40.00
    consumed=36.4%  status=OK
    gpu_hours=10.90  requests=4
      - feature-store-batch: $8.05 (55.4% of team spend, 6.20 GPU-hrs)
      - model-eval-job: $6.50 (44.6% of team spend, 4.70 GPU-hrs)

Unattributed usage ("who spent this?"):
  4 usage records with no team tag: ['use-401', 'use-402', 'use-403', 'use-404']
  total_unattributed_cost_usd=$36.39
  pct_of_cluster_spend=12.22% (warn threshold: 5.0%)
  flagged=True

Wrote full report to cost_attribution_report.json
```

### The result this dataset is built to demonstrate

- **`recommendations` is over budget, and one service is almost entirely why.** The team's total
  spend (`$234.66`) is `156.4%` of its `$150.00` monthly budget — but the per-service breakdown is
  what actually tells a platform reviewer where to look: `candidate-generation-batch` alone accounts
  for `96.8%` of that spend (`$227.15` of `$234.66`), driven by a multi-day retraining run with
  gradually increasing GPU-hours per job (`18.0` &rarr; `22.0` &rarr; `25.0`). A report that only
  printed the team's blended total would tell an on-call reviewer *that* something is wrong without
  telling them *what to actually go fix* — this is Week 10's aggregation-hides-detail point, made
  concrete for cost instead of latency or quality.
- **The other two teams are healthy, and the breakdown shows genuinely distributed cost, not a
  single driver.** `search-relevance` (`24.5%` of budget) and `platform-ml` (`36.4%` of budget) each
  split their spend fairly evenly across two services — neither has anything close to
  `candidate-generation-batch`'s `96.8%` concentration, which is exactly the contrast that makes the
  `recommendations` finding legible instead of just one number among several.
- **`12.22%` of the cluster's total spend is unattributed — more than double the `5.0%` warning
  threshold.** Four usage records (`use-401` through `use-404`, `$36.39` total) arrived with
  `"team": null` — ad-hoc notebook sessions and an unlabeled inference job that consumed real
  GPU-hours and real tokens with nobody's name attached. This is the whole point of the exercise:
  11.5's own worked example describes an $18,000 unattributed weekend spike that was never traced to
  a cause and recurred the following month, precisely because nothing surfaced the gap as a real,
  sized, flaggable number. This dataset's `12.22%` is exactly that same finding, made small enough to
  reason about by hand and verify precisely.

`cost_attribution_report.json` (written by this run, `team_totals` and `budget_status` sections
condensed for readability — the real file has the full per-service breakdown for every team):

```json
{
  "period_label": "August 2026 (partial, days 1-5)",
  "budget_status": {
    "search-relevance": {
      "budget_usd": 50.0,
      "actual_cost_usd": 12.243,
      "consumed_pct": 24.49,
      "status": "OK"
    },
    "recommendations": {
      "budget_usd": 150.0,
      "actual_cost_usd": 234.665,
      "consumed_pct": 156.44,
      "status": "OVER BUDGET"
    },
    "platform-ml": {
      "budget_usd": 40.0,
      "actual_cost_usd": 14.551,
      "consumed_pct": 36.38,
      "status": "OK"
    }
  },
  "unattributed_usage": {
    "usage_ids": ["use-401", "use-402", "use-403", "use-404"],
    "total_unattributed_cost_usd": 36.39,
    "total_cluster_cost_usd": 297.849,
    "pct_of_cluster_spend": 12.22,
    "warn_threshold_pct": 5.0,
    "flagged": true
  }
}
```

(`total_cost_usd` for `recommendations` prints as `$234.66` in the human-readable report above —
the raw JSON's `234.665` reflects ordinary floating-point summation of the underlying per-record
`cost_usd` values, not a bug, and doesn't change the `OVER BUDGET` verdict either way.)

## Design notes (why it's built this way)

- **`compute_team_totals` groups by team, then by `service` within that team, before computing
  anything** — latency percentiles, token/cost totals, and quality rate in Week 10's build; here,
  GPU-hours, cost, and `cost_share_pct`, all computed *within* each team's own requests, never
  blended across the fleet first. This is Week 10's aggregation-hides-detail point made concrete for
  cost: a single `$234.66` team total completely hides that one service is responsible for `96.8%`
  of it.
- **`compute_budget_status` reports a row for every team in `team_budgets.json["teams"]`, not just
  the teams present in `team_totals`** — a team with a budget and zero usage this period
  (`actual_cost_usd: 0.0`, `consumed_pct: 0.0`, `status: "OK"`) is a valid, reportable state, and
  silently dropping it because there's no dict key to iterate over would be a real bug, not a
  harmless omission.
- **`flag_unattributed_usage` is computed from the full, unfiltered `records` list — never from a
  pre-filtered subset** — this is deliberate: the function's entire job is to find what
  `compute_team_totals` was correctly told to exclude, and size it. Filtering unattributed records
  out anywhere earlier in the pipeline would make them invisible to every downstream computation,
  including this one.
- **`compute_budget_status`'s `consumed_pct` guards a zero budget the same way Week 10's error-budget
  math guarded a zero `allowed_failures`** — `0.0%` if there's also zero actual cost (a genuinely
  unused, zero-budget team), `inf`% if there's any cost at all against a zero-tolerance budget,
  rather than crashing the whole report on a division by zero.

## Checking your work

If you're comparing this against your own filled-in `codebase/exercises/week-11/session-11.6/`
attempt: run the script against the provided files and confirm your output matches this file's,
number-for-number.
