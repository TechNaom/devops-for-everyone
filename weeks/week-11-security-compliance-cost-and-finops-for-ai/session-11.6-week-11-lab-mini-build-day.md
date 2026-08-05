# Session 11.6: Week 11 Lab — Mini Build Day

**Week:** 11 — Security, Compliance, Cost & FinOps for AI
**Format:** Live build session + self-paced extension + quiz
**Reading time:** ~15 minutes (this session is mostly building, not reading)

---

## Why this chapter exists

Five sessions in, Week 11 built the whole discipline of taking an AI system that's already
instrumented and already has a real SLO (Week 10's closing argument) and making it secure,
compliant, and cost-accountable: what DevSecOps actually means beyond "we added a scanner,"
and the specific, well-documented way shift-left security backfires when a full ruleset goes
into blocking mode with no curation and no ownership plan (Session 11.1); why secrets sprawl is
a structural problem rather than a discipline failure, and what a real vault buys beyond
"the value is encrypted" — dynamic short-lived credentials, an audit trail, centralized rotation
(Session 11.2); the software supply chain, SBOMs, and verifying what's actually running in a
build versus what's merely declared in a manifest (Session 11.3); why prompt injection can't be
"solved" the way SQL injection was, and the reframe from preventing an injection to bounding what
a successfully-tricked model is actually *allowed* to do (Session 11.4); and why AI infrastructure
cost is structurally different from ordinary cloud cost — idle GPU capacity is full-price idle
capacity, token-metered spend is a wide per-request distribution, and one aggregate bill can never
distinguish a popular feature from a runaway job (Session 11.5). Today, none of that is new
information. Today is about proving to yourself that it connects, by building a cost-attribution
dashboard for a multi-team shared GPU cluster — the exact tool Session 11.5 left as unfinished
business, and the exact shape of the "who spent this?" problem this whole week has been circling
from different angles.

This is the same instinct Session 10.6 built at the end of Week 10, aimed at a different layer of
the stack. There, the discipline was that a service that never technically errors isn't
automatically a service that's actually working — a real SLO has to check a genuine quality signal,
not just availability, with the same error-budget rigor applied to both. Here, that same discipline
holds one layer up, on cost instead of reliability: a shared GPU cluster that's fully utilized and
"within budget on average" isn't automatically a cluster anyone can actually account for — a real
cost-attribution system has to check whether every dollar of spend can be tied to a team, not just
whether the total looks reasonable, and it has to treat unattributed spend as a real, sized,
flaggable finding, not a rounding error silently dropped from the report. The whole week's worth of
judgment calls — blocking vs. advisory security gates, vault-backed secrets with real rotation,
supply-chain provenance, infrastructure-layer blast-radius containment, and cost attribution with a
real budget check — has to show up in one small, connected tool, not five separate facts recited on
a quiz.

---

## Part 1: System Design — What the Finished Build Actually Looks Like

Today's build is one small, complete simulation of cost governance for a shared GPU cluster: a
structured usage log standing in for real per-request metering data, a per-team-per-service cost
breakdown computed from it, a budget check against each team's monthly allocation, and — the
session's central point — an explicit flag for every dollar of spend that can't be attributed to
any team at all.

**The shape, end to end:**

- **`cluster_usage_log.json` — a simulated structured log of GPU usage records from a shared
  cluster serving multiple teams' AI workloads.** Each entry has a `usage_id`, a `team` field
  (a string, or `null` if the job was never tagged with an owning team — 11.5's "who spent
  this?" problem, made a first-class field instead of a footnote), a `service`, `gpu_type`,
  `gpu_hours`, `gpu_cost_usd`, `input_tokens`/`output_tokens`, `token_cost_usd`, a full `cost_usd`
  (captured at the moment the usage happened, the same "capture cost at the event, not
  reconstructed from a monthly bill" discipline Week 10 built for token cost and 11.5 built for
  GPU-hours), and a `timestamp`.
- **`team_budgets.json` — each known team's monthly GPU budget**, plus an
  `unattributed_warn_threshold_pct` — the percentage of total cluster spend that's allowed to go
  unattributed before it gets flagged as a real problem, not just noted in passing.
- **One tool, `cost_attribution_dashboard.py`, that reconciles both files into a full
  cost-attribution report.** It computes a per-team, per-service cost breakdown (11.5's
  attribution argument, made concrete — and Week 10's aggregation-hides-detail point, applied to
  cost instead of latency), a budget-consumed check per team (showback math, turned into a real,
  spendable number the way Week 10 turned an SLO target into a real error budget), and — the piece
  a "done technically" version skips — a sized, flagged report of every usage record that
  arrived with no team tag at all.
- **The tool writes a full computed report, not just a printed verdict.** `cost_attribution_report.json`
  is the tool's real output — the same principle Session 9.6's `routing_log.json` and Session
  10.6's `observability_report.json` established in the two weeks before this one, now applied to
  a cost report instead of a routing decision or an observability snapshot.

<div class="diagram">
System shape

cluster_usage_log.json (11.5)              team_budgets.json (11.5)
  [{usage_id, team (or null),                {unattributed_warn_threshold_pct,
    service, gpu_type, gpu_hours,              teams: {team: {monthly_budget_usd}}}
    gpu_cost_usd, input_tokens,
    output_tokens, token_cost_usd,
    cost_usd, timestamp}, ...]
              \                                              /
               \                                            /
                v                                          v
                        cost_attribution_dashboard.py
                        1. compute_team_totals        -- per-team, per-SERVICE cost breakdown
                        2. compute_budget_status        -- showback math: consumed % vs. budget
                        3. flag_unattributed_usage      -- "who spent this?" as a sized, flagged number
                                  |
                                  v
                  cost_attribution_report.json
                  (the durable artifact a real FinOps dashboard would actually read)
</div>

Notice what this deliberately is, and isn't. It isn't a real cost-management platform — there's no
real cloud billing API, no real GPU scheduler, no real usage-metering agent anywhere, and
`cluster_usage_log.json`'s entries are simulated, not real captured billing data. It *is* a real,
structurally complete simulation of the full metering-to-accountability chain this week's other
five sessions built the argument for: structured, per-usage-record data with a team tag as the
attributable field, exactly the metadata discipline 11.5 argues every request needs (11.5); a
per-service breakdown within each team, so a report never accidentally launders one runaway service's
spend into an acceptable-looking team average (Week 10's aggregation-hides-detail point, reused);
a real budget check, not just a number on a dashboard nobody's accountable to (11.5's
showback-vs-chargeback groundwork); and unattributed spend treated as a first-class, sized,
flaggable finding — the direct fix for the $18,000 unexplained weekend spike 11.5's own worked
example describes. Whether this build actually embodies the week's judgment calls — or just
technically runs — is exactly what Part 3 walks through.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Two input files: <code>cluster_usage_log.json</code> (a simulated structured log of GPU usage records, some tagged by team and some not) and <code>team_budgets.json</code> (each team's monthly budget plus an unattributed-spend warning threshold).</li>
<li>One tool computes a per-team, per-service cost breakdown, a budget check per team, and a sized, flagged report of unattributed spend — then writes a full report, not just a printed verdict.</li>
<li>No real billing API, GPU scheduler, or metering agent anywhere — this is a stdlib-only simulation, consistent with every other exercise in this course.</li>
</ul>
</div>

---

## Part 2: The Build, Step by Step

**Step 1 — Design the usage log's shape before writing any aggregation logic.**
`cluster_usage_log.json` needs `team` to be genuinely nullable, not just usually populated — the
whole point of Session 11.5's argument is that "usage happened" and "usage is attributable to a
team" are different claims, and the data model has to be able to represent a real GPU-hour that
cost real money and still has nobody's name on it.

**Step 2 — Never blend one team's usage into a single number without a service breakdown.** This is
Week 10's aggregation-hides-detail argument, applied to cost: a team's total spend being "within
budget" can still hide one specific service inside that team quietly driving nearly all of it.

```python
def compute_team_totals(records):
    attributed = [r for r in records if r.get("team")]
    # group by team, THEN by service WITHIN each team -- never blend across services first
    ...
```

**Step 3 — Compute the budget check for every known team, not just the ones with usage this
period.** A team with a budget and zero usage this period is a valid, reportable state — silently
dropping it from the report because there's no dict key for it yet is a bug, not a shortcut.

**Step 4 — Never let an untagged usage record silently disappear from the report.** A "done
technically" version filters `records` down to only the ones with a `team` before computing
anything at all, which makes the untagged records vanish instead of getting surfaced as a real,
sized problem — exactly the gap 11.5's unattributed-spike story describes costing a real team a
second unexplained incident the following month.

```python
def flag_unattributed_usage(records, team_budgets):
    unattributed = [r for r in records if not r.get("team")]
    # sum their cost, size it against total cluster spend, and FLAG it -- don't just count it
    ...
```

**Step 5 — Write the full computed report back out, not just print it.**
`cost_attribution_report.json` is the tool's real output — the same principle Session 9.6's
`routing_log.json` and Session 10.6's `observability_report.json` established in the two prior
weeks, now applied to a cost-attribution report instead of a routing decision or an observability
snapshot.

<details class="go-deeper">
<summary>Go Deeper: why flag unattributed usage as its own signal instead of just excluding it from the report</summary>
<p>
It would be simpler to just filter unattributed records out before computing anything — the report
would still "balance," every number would still add up cleanly to a subset of the total, and nothing
would technically break. That's exactly the trap: a clean-looking report that silently excludes 12%
of real cluster spend isn't a more honest report, it's a report that's wrong about the cluster's
actual state in the specific way that matters most to a FinOps practice. Session 11.5's own worked
example is the proof this session's build is designed to avoid repeating: an $18,000 weekend spike
with no per-job tagging was never traced to a cause, got absorbed as an unexplained anomaly, and
recurred the following month precisely because nothing about the underlying attribution gap ever got
fixed — only the one incident got closed out. Treating unattributed spend as a first-class,
percentage-sized, threshold-flagged finding is what turns "some cost we can't explain" from a
footnote into the kind of number a platform team is actually accountable for driving down, the same
way Session 10.6 refused to let a quality SLI collapse into an informal aside on top of an
availability number.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Five steps: design the log's shape with a genuinely nullable <code>team</code> field &rarr; never blend a team's spend without a per-service breakdown &rarr; compute budget status for every known team, not just the ones with usage &rarr; never let untagged usage silently disappear &rarr; write the full report back out.</li>
<li>Usage happening and usage being attributable to a team are different claims — a real cost-attribution report has to check both.</li>
<li>The tool's real output is a full computed report, not a printed verdict.</li>
</ul>
</div>

---

## Part 3: "Done Well" vs. "Done Technically"

It's entirely possible to write a tool that reads both files, prints a plausible-looking report,
and technically "runs" — while still missing the actual judgment calls this week spent five
sessions building.

<div class="what-is">
<span class="label">Done technically (passes, but misses the point)</span>
A version of this build that filters `cluster_usage_log.json` down to only records with a `team`
tag before computing anything — on the reasoning that "we can't attribute cost to nobody, so just
skip those rows" — will run cleanly against this session's own data and report three teams, each
with a clean, defensible-looking budget number. That report isn't just incomplete, it's actively
misleading about the cluster's real state: it silently drops <code>12.22%</code> of the cluster's
actual spend — four real usage records, real GPU-hours, real dollars — with no trace that they ever
existed in the source data at all. Separately, a version of <code>compute_team_totals</code> that
reports one blended cost number per team without a per-service breakdown "looks" done — the
<code>recommendations</code> team's total (<code>$234.67</code>, well over its <code>$150</code>
budget) is correct — while silently hiding that a single service,
<code>candidate-generation-batch</code>, is responsible for <code>96.8%</code> of that team's spend,
leaving an on-call FinOps reviewer with a number to be alarmed about and nothing to actually go
fix.
</div>

<div class="what-is">
<span class="label">Done well (the actual goal)</span>
Unattributed usage gets the exact same first-class treatment as attributed usage — sized, summed,
and checked against a real warning threshold, because 11.5's whole argument is that cost nobody can
attribute is cost nobody is accountable for, not a rounding error safe to drop from the report.
Every aggregate metric — a team's total cost, its GPU-hours, its per-service breakdown — is computed
*within* the right grouping before anything gets blended, so a report never accidentally launders
one runaway service's spend into an acceptable-looking team average. And the tool's real output is a
written report an actual FinOps dashboard or a chargeback process could consume, not a transcript
that only exists in whoever happened to be watching the terminal. Attribution, the budget check, and
the unattributed-spend flag are treated as one connected system with a consistent standard applied
everywhere, the way Session 11.5 argued a real cost-governance practice has to be — not two careful
checks (per-team cost, per-team budget) and one silently skipped one (what fraction of spend nobody
can explain).
</div>

<p>
The distinction that matters isn't more fields, or a fancier dashboard — it's whether unattributed
spend is actually treated as first-class, flaggable evidence the same way a budget overrun is, and
whether an aggregate number is actually computed at the right granularity to be useful, instead of
blended down to something that merely looks tidy. That's the same lesson Session 10.6 taught for a
quality SLI a "done technically" build would have skipped entirely, now one layer up the stack, on
cost instead of reliability: a build that runs without error and a build that actually embodies the
week's judgment calls are not the same claim, and only one of them is actually done.
</p>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Filtering out untagged records before computing anything produces a report that's not just incomplete but actively misleading — this session's own data has real, sizable spend that would silently vanish.</li>
<li>A "done technically" team-total blends every service's cost into one number; a "done well" one breaks it down per service, so the specific cost driver is visible, not averaged away.</li>
<li>Attribution, budget status, and the unattributed-spend flag are one connected system applying a consistent standard everywhere — not two careful checks and one silently skipped one.</li>
</ul>
</div>

---

## Part 4: Reflection — What Clicked, What's Still Fuzzy

Before Week 11's written exam, take five honest minutes to answer these for yourself:

- Could you explain, without looking back at any chapter, why a shared GPU cluster that's "within
  budget on average" can still have a real accountability problem — not "it depends," but the
  actual reason unattributed usage has to be tracked as its own sized, flagged signal rather than
  quietly excluded? If that's fuzzy, Session 11.5's Part 3 is worth a second pass.
- When you filled in `compute_team_totals`, did it occur to you immediately that the per-service
  breakdown needed to happen *within* each team before anything else, or did you first write a
  version that reported one number per team and only noticed the problem when
  `candidate-generation-batch` turned out to be the actual story?
- If someone handed you this exact tool and its two input files right now and asked "would you
  trust this report to actually catch the next unexplained spend spike the way Session 11.5's
  cluster missed one," could you give a real answer — naming what you'd want alerted immediately
  versus what's fine to review at the next regular budget check-in?

This isn't busywork. Week 12 builds directly on top of the assumption that a system like this one is
already secured, already cost-accountable, and already has the infrastructure-layer discipline this
week built — because MLOps/LLMOps Deep Dive raises the next layer of this same question: once a
model is running securely, observably, and with its cost honestly attributed, what does it actually
take to run its whole lifecycle — training, evaluation, fine-tuning, and eventual retirement — as
real infrastructure instead of a one-off script.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Shaky on why unattributed spend deserves its own flagged signal &rarr; Session 11.5. Shaky on the blocking-vs-advisory judgment behind the whole week &rarr; Session 11.1. Shaky on how a rate limit or a tool-permission scope doubles as both a security and a cost control &rarr; Session 11.4.</li>
<li>Being able to say which of a budget overrun, an unattributed-spend flag, or a per-service cost spike deserves a loud alert versus a quiet review-later note is the specific skill this build builds.</li>
<li>Honest self-assessment now is cheaper than discovering a gap later.</li>
</ul>
</div>

---

## Points to Remember

- **Usage happening and usage being attributable to a team are different claims.** `team` is a
  genuinely nullable field, and a real cost-attribution report has to represent — not silently
  drop — a usage record that cost real money and has nobody's name on it.
- **Every aggregate cost number is computed at the right granularity before it's ever blended
  up.** `compute_team_totals` groups by team, then by service *within* that team — a single
  blended team total can hide that one service is the actual cost driver, the same
  aggregation-hides-detail risk Week 10 built for latency and quality.
- **The budget check runs for every known team, not just the ones with usage this period.** A
  team with a budget and zero spend is a valid, reportable state — dropping it because there's no
  usage to key a dict entry off of is a bug.
- **Unattributed spend is a first-class, sized, threshold-flagged signal — never a silently
  dropped subset of the data.** `flag_unattributed_usage` treats "who spent this?" the way Session
  10.6 treated a quality SLI: a real, budget-consuming (here, attribution-consuming) finding, not
  an informal aside.
- **This build reuses every earlier session's rules as one connected system, not five separate
  facts.** Shift-left's blocking-vs-advisory judgment explains what actually deserves urgent
  attention versus a routine review (11.1); secrets-vault discipline explains why scoping and
  audit trails matter for the credentials that gate this exact data (11.2); supply-chain
  provenance explains why "what's declared" and "what's actually running" have to be checked
  separately (11.3); infrastructure-layer blast-radius thinking explains why a rate limit or a
  tool scope is a cost control as much as a security one (11.4); and GPU cost structure plus
  attribution explains why this report has to check both a budget and an unattributed-spend
  threshold, not just one (11.5).

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-11/session-11.6-quiz.md`](../../assessments/quizzes/week-11/session-11.6-quiz.md) · Answer key: [`assessments/answer-keys/week-11/session-11.6-quiz-answers.md`](../../assessments/answer-keys/week-11/session-11.6-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk me through how you'd design a cost-attribution dashboard for a shared GPU cluster —
   what does the usage-metering layer actually need to capture, what does the report itself need
   to compute, and why would a per-team total alone not be enough?"*
2. *"A shared cluster's monthly bill is within the aggregate budget, but a teammate says there's
   still a real accountability problem. What would you check, and how would you turn 'we can't
   fully explain this spend' into something with the same rigor as a budget check — a real,
   sized, flaggable number, not just an informal aside?"*
3. *"Your dashboard reports the right total cost for a team, but nobody can tell which service is
   actually driving it. What's actually wrong with the implementation?"*
4. *"Design the three things this session's cost-attribution report needs to compute — what are
   they, and what's the actual difference between a team going over budget and cluster spend
   going unattributed?"*
5. *"If you had to pick exactly one signal — a team budget overrun, an unattributed-spend
   threshold breach, or a single-service cost spike within a team — to escalate immediately versus
   just log for the next review, which would you pick, and why not the others?"*

The full Week 11 written exam, covering all six sessions, is in [`assessments/written-exams/week-11-exam.md`](../../assessments/written-exams/week-11-exam.md).

---

## Core path — guided activity

Build the full `cost_attribution_dashboard.py` described in Part 1 — implement `compute_team_totals`,
`compute_budget_status`, and `flag_unattributed_usage` — then run it against the provided
`cluster_usage_log.json` + `team_budgets.json`, and confirm your printed report and
`cost_attribution_report.json` match the reference solution exactly: `recommendations` at `156.4%`
of budget (`OVER BUDGET`), driven `96.8%` by `candidate-generation-batch` alone, alongside
`12.22%` of total cluster spend (`$36.39`, four usage records) flagged as unattributed against a
`5.0%` warning threshold. Full starter structure:
[`codebase/exercises/week-11/session-11.6/`](../../codebase/exercises/week-11/session-11.6/).

## Pro path — extended challenge

Extend `cost_attribution_dashboard.py` with one additional, genuinely useful signal of your own
design — for instance, a per-service cost-per-GPU-hour average (useful for spotting whether a more
expensive GPU type is actually earning its cost), or a rolling comparison against the *previous*
period's per-team totals, so a sudden week-over-week jump is visible even for a team that's still
technically within its monthly budget. Then write a short paragraph, from a platform FinOps
reviewer's seat, on whether you'd escalate this dataset's `candidate-generation-batch` cost spike
immediately or let it wait for the next scheduled budget review — the same required-vs-advisory line
Sessions 1.6 through 10.6 have each raised, now applied to a shared GPU cluster's cost report.

## What's next

**Week 11's written exam** covers all six sessions — DevSecOps and shift-left security, secrets
management, supply chain security, prompt injection defense at the infrastructure layer, FinOps for
AI, and this session's synthesis build. Week 12 picks up with MLOps/LLMOps Deep Dive, building
directly on the assumption that a system like the one built today is already secured, already
instrumented, and already cost-accountable — and asking what it actually takes to run that system's
whole model lifecycle as real infrastructure.
