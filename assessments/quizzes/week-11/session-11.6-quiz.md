# Session 11.6 Quiz: Week 11 Lab — Mini Build Day

Ten questions, mixed format, drawing across all five of this week's topics — DevSecOps and
shift-left security (11.1), secrets management (11.2), supply chain security (11.3), prompt
injection defense at the infrastructure layer (11.4), and FinOps for AI (11.5) — plus this
session's own cost-attribution build. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** `cluster_usage_log.json` shows a shared GPU cluster where the
`recommendations` team's total spend (`$234.66`) is `156.4%` of its `$150.00` monthly budget. What's
the correct interpretation, on its own, of that one fact?

A. The team is over budget — full stop, no further investigation is useful
B. The team is over budget, but that number alone doesn't say *why* — a per-service breakdown is needed to know whether the overrun is spread evenly or driven by one specific workload
C. A budget overrun on a shared cluster is always a tagging problem, not a real spend problem
D. Since the team is clearly identified, this isn't a case the dashboard needs to flag at all

---

**2. (Short answer)** `compute_team_totals` computes a `service_breakdown` *within* each team's own
records, rather than stopping at one blended `total_cost_usd` per team. Explain the design judgment
behind that choice, and name the specific finding in this session's own dataset that a
per-team-only report would have missed entirely.

---

**3. (Scenario)** `flag_unattributed_usage` reports that `12.22%` of this cluster's total spend
(`$36.39` across 4 usage records) has no team tag at all, against a `5.0%` warning threshold. A
teammate argues this is fine to ignore because "$36.39 is a small number compared to the cluster's
total spend." Using this session's framing, explain what's actually wrong with dismissing this
finding on that basis.

---

**4. (Multiple choice)** `compute_budget_status` iterates over every team listed in
`team_budgets.json["teams"]`, not just the teams that appear in the `compute_team_totals` result.
Why does this distinction matter?

A. It doesn't — every team with a budget always has at least one usage record in practice
B. A team with a budget and zero usage this period is a valid, reportable state (`actual_cost_usd: 0.0`, `status: "OK"`) — iterating only over teams with usage would silently drop that team from the report entirely
C. `team_budgets.json` is only used to look up dollar amounts, never to decide which teams to report on
D. This distinction only matters if a team's budget is exactly `$0`

---

**5. (Short answer)** A "done technically" version of this session's build might filter
`cluster_usage_log.json` down to only records with a non-null `team` field *before* computing
anything at all. Using this session's "done well vs. done technically" framing, explain what such a
version would report about this specific dataset, and why that report would be actively misleading
to a platform team relying on it — not just incomplete.

---

**6. (Scenario)** Session 11.1 established a blocking-vs-advisory split for shift-left security
findings, with secret scanning as the deliberate exception that always blocks. If you were designing
an equivalent split for *this session's* cost-attribution findings — a team budget overrun, a
single-service cost spike within a team, and an unattributed-spend threshold breach — which of the
three, if any, deserves the same "always escalate immediately, no exception" treatment secret
scanning gets in 11.1, and why?

---

**7. (Multiple choice)** Session 11.2 argued a secrets vault's real value is dynamic short-lived
credentials, an audit trail, and centralized rotation — not encryption at rest. Which of this
session's own design choices reflects the *same underlying principle* (a system's real value is in
what it makes actionable and attributable, not just in storing data correctly)?

A. Storing `cost_usd` as a float instead of an integer number of cents
B. Writing the full computed report to `cost_attribution_report.json` instead of only printing it to the terminal
C. Using JSON instead of CSV for the input files
D. Naming the script `cost_attribution_dashboard.py` instead of `cost_report.py`

---

**8. (Short answer)** Session 11.4 argues that infrastructure-layer defense against prompt injection
works by bounding what a tricked model is *allowed* to do, not by detecting every trick. Explain how
`flag_unattributed_usage`'s design reflects a related idea — bounding what can go unnoticed, rather
than trying to catch every individual untagged job as it happens.

---

**9. (Scenario)** Session 11.5's own worked example describes an $18,000 unattributed weekend spike
on a shared cluster that was never traced to a cause and recurred the following month. Explain,
specifically, which of this session's three functions is the direct fix for that failure mode, and
why a fix at the *reporting* layer (flagging unattributed spend) is different from — and doesn't by
itself replace — a fix at the *scheduling* layer (requiring a team tag before a job can even be
submitted).

---

**10. (Multiple choice)** In `compute_budget_status`, `consumed_pct` is computed as
`actual_cost_usd / budget_usd * 100` when `budget_usd > 0`. What should the function do when
`budget_usd` is exactly `0`?

A. Raise an exception immediately, since a `$0` budget is always a data error
B. Always return `100.0`, since any spend against a zero budget is "fully consumed"
C. Return `0.0%` if `actual_cost_usd` is also `0` (nothing spent, nothing to report), or `inf`% if there's any actual cost at all against a zero-tolerance budget — guarding the division rather than crashing
D. Skip that team's row entirely and omit it from the report

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-11/session-11.6-quiz-answers.md`](../../answer-keys/week-11/session-11.6-quiz-answers.md)*
