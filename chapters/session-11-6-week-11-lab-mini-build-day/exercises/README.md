# Exercise: `cost_attribution_dashboard.py` — Usage Log → Attribution → Budget → Unattributed-Spend Flag, End to End

**Session 11.6 — Week 11 Lab: Mini Build Day**
**Format:** Fill in 3 TODO functions (stdlib only, no real billing API or GPU scheduler access required) — ~45–60 minutes
**Files provided here:** `cost_attribution_dashboard.py`, `cluster_usage_log.json`, `team_budgets.json`

---

## Why this exercise

Every prior session this week built one layer of security and cost governance in isolation: what
DevSecOps actually means and how a curated blocking-vs-advisory policy avoids alert fatigue (11.1);
why secrets sprawl is structural, and what a real vault buys beyond encryption (11.2); the software
supply chain, SBOMs, and verifying what's actually running versus what's merely declared (11.3);
why prompt injection can't be prevented, only bounded, at the infrastructure layer (11.4); and why
AI infrastructure cost is structurally different, plus the case for token-cost attribution and
showback/chargeback (11.5). Today's build is the synthesis — one small tool that reconciles usage
data, per-team attribution, a real budget check, and an unattributed-spend flag against a shared GPU
cluster's data, the way a real FinOps platform team's cost-accountability tooling actually has to
work.

There's no `project/` folder for this session — this tool *is* the week's capstone, in the same
spirit as Session 10.6's `instrument_ai_service.py` one week ago.

## What you're building

`cost_attribution_dashboard.py` reads two JSON files and produces a full cost-attribution report:

- **`cluster_usage_log.json`** — a simulated structured log of 22 usage records from a shared GPU
  cluster serving three teams' AI workloads, plus four untagged records. Each entry already carries
  the fields a real usage-metering layer would have captured at the moment of usage (the same
  "capture cost AT THE EVENT, not reconstructed later from a bill" discipline Week 10 built for
  token cost, applied here to GPU-hours): `usage_id`, `team` (a string, or `null` if the job was
  never tagged with an owning team), `service`, `gpu_type`, `gpu_hours`, `gpu_cost_usd`,
  `input_tokens`/`output_tokens`, `token_cost_usd`, `cost_usd` (the record's full cost), and
  `timestamp`.
- **`team_budgets.json`** — `period_label`, `unattributed_warn_threshold_pct` (a percentage), and a
  `teams` dict mapping each known team to `{"monthly_budget_usd": ...}` — this cluster's first real
  cost-governance policy, with both a per-team budget and an explicit tolerance for unattributed
  spend, exactly as 11.5's attribution and showback argument requires.

Your job is to fill in three functions:

1. **`compute_team_totals(requests)`** — a per-team, per-service cost breakdown (Week 10's
   aggregation-hides-detail point, applied to cost): total GPU-hours, total cost, and a breakdown of
   each team's own services, because a single blended team total can hide the one service actually
   driving the spend.
2. **`compute_budget_status(team_totals, team_budgets)`** — each team's spend as a percentage of its
   monthly budget, computed for *every* known team, not just the ones with usage this period (11.5's
   showback math, made a real, spendable number).
3. **`flag_unattributed_usage(records, team_budgets)`** — every usage record with no team tag, its
   total cost, and what percentage of the *entire cluster's* spend that represents. This is the whole
   point of the exercise — 11.5's central "who spent this?" problem, made concrete and sized instead
   of silently dropped.

Full docstrings for each TODO, including exact expected field names and edge cases (teams with zero
usage, a zero-budget guard, zero total cluster spend), are in the starter file itself — read them
closely before writing any code.

## The tasks

### Task 1 — Read both input files before writing any code

Open `cluster_usage_log.json` and `team_budgets.json` side by side. Which records have
`"team": null`? Which team's total spend looks like it might already be over its monthly budget?
Within that team, does the spend look evenly spread across its services, or does one service look
like it's doing most of the damage? Know what the data actually says before writing a check against
it — the punchline of this exercise only lands if you've noticed the pattern in the raw data first.

### Task 2 — Implement `compute_team_totals`

The trap here is the same one Week 10 warned about, applied to cost: it's tempting to compute one
total cost per team and stop. Don't — group each team's records by `service` *within* that team, and
compute a `cost_share_pct` for each service (that service's cost as a percentage of the team's total
cost). Also remember: records with `"team": null` belong to nobody yet and must be excluded here
entirely — Task 4 is the only place they get handled.

### Task 3 — Implement `compute_budget_status`

Iterate over *every* team listed in `team_budgets.json["teams"]`, not just the teams that show up in
your `team_totals` result — a team with a budget and zero usage this period is still a valid,
reportable row, not a missing key. Guard the division so a team with a `0` budget doesn't crash the
script (`0.0%` consumed if there's also zero actual cost, `inf`% otherwise).

### Task 4 — Implement `flag_unattributed_usage`

Collect every record where `team` is falsy (`None`, missing, or empty string), sum their `cost_usd`,
and compare that sum — as a percentage of the *entire* cluster's total spend (attributed and
unattributed combined) — against `team_budgets.json["unattributed_warn_threshold_pct"]`. Guard
against a total cluster spend of `0`.

### Task 5 — Run it and confirm your output matches the reference

```
python cost_attribution_dashboard.py cluster_usage_log.json team_budgets.json
```

You should see: **`search-relevance`** at `24.5%` of its `$50.00` budget (`OK`), **`recommendations`**
at **`156.4%`** of its `$150.00` budget (**`OVER BUDGET`**) — driven `96.8%` by a single service,
`candidate-generation-batch` — and **`platform-ml`** at `36.4%` of its `$40.00` budget (`OK`). And,
critically: **`12.22%`** of total cluster spend (**`$36.39`**, four usage records) flagged as
unattributed against a `5.0%` warning threshold. Compare your printed report and the written
`cost_attribution_report.json` against
[`codebase/solutions/week-11/session-11.6/README.md`](../../../codebase/solutions/week-11/session-11.6/README.md),
which has the exact verified output.

## Debug the Reasoning

If you'd implemented `compute_team_totals` by filtering `cluster_usage_log.json` down to only
records with a `team` tag *before* doing anything else in the script — reasoning "we can't attribute
cost to nobody, so just drop those rows early" — the script would still run, still print a report,
and still look "done." It would also silently report a cluster where every dollar of spend is
accounted for. Using this session's "done well vs. done technically" framing: what's actually missing
from that version, and why would a platform team relying on it get blindsided by exactly the problem
Session 11.5's own unattributed-cluster-spike story describes?

*Hint:* think about what happens to those four `"team": null` records the moment they're filtered
out before `flag_unattributed_usage` ever gets a chance to see them. Does the report even have a way
to know they existed?

## What "done" looks like

- All three TODO functions are implemented — no `NotImplementedError` left anywhere.
- Running the script against the provided files produces the exact numbers above: `recommendations`
  at `156.4%` of budget (driven `96.8%` by `candidate-generation-batch`), and `12.22%` of cluster
  spend flagged as unattributed.
- You can explain, in your own words, why `compute_budget_status` has to report a row for every team
  in `team_budgets.json`, even one with zero usage this period.
- You can explain why unattributed usage gets its own sized, flagged calculation instead of being
  filtered out early, and what it would mean — practically, for a platform FinOps reviewer — to only
  ever compute per-team budgets and never check for unattributed spend at all.

## Checking your work

Compare your filled-in file against the worked reference in
[`codebase/solutions/week-11/session-11.6/`](../../../codebase/solutions/week-11/session-11.6/), which
includes the fully implemented `cost_attribution_dashboard.py` plus a README documenting real,
verified output.

## Pro path

Extend `cost_attribution_dashboard.py` with one additional, genuinely useful signal of your own
design — for instance, a per-service cost-per-GPU-hour average (useful for comparing whether a more
expensive GPU type is actually earning its cost), or a rolling comparison against the previous
period's per-team totals, so a sudden week-over-week jump is visible even for a team that's still
technically within its monthly budget. Then write a short paragraph, from a platform FinOps
reviewer's seat, on whether you'd escalate this dataset's `candidate-generation-batch` cost spike
immediately or let it wait for the next scheduled budget review — the same required-vs-advisory line
Sessions 1.6 through 10.6 have each raised, now applied to a shared GPU cluster's cost report
specifically.
