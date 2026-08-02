# Session 10.6: Week 10 Lab — Mini Build Day

**Week:** 10 — Observability & SRE for AI Systems
**Format:** Live build session + self-paced extension + quiz
**Reading time:** ~15 minutes (this session is mostly building, not reading)

---

## Why this chapter exists

Five sessions in, Week 10 built the whole discipline of actually knowing whether a system is
healthy, not just whether it technically ran without crashing: what metrics, logs, and traces are
each actually for, and the debugging flow (metrics tell you *something* is wrong, traces tell you
*where*, logs tell you *why*) that only works if all three exist (Session 10.1); the concrete
instrumentation decisions that make that flow operational — structured logging with a request ID
threaded through every log line, the four golden signals, one span per external call, and a
dedicated span type for LLM calls specifically (Session 10.2); the actual math behind SLOs, SLAs,
and error budgets, and the real conversations that math is designed to enable (Session 10.3); why
an AI system specifically needs signals a normal web service doesn't — token-cost tracking,
per-model latency percentiles, and a drift/hallucination signal that a clean HTTP 200 can never
capture (Session 10.4); and how to actually run an incident and a game day once something in this
whole stack breaks, with on-call discipline that holds under real pressure (Session 10.5). Today,
none of that is new information. Today is about proving to yourself that it connects, by
instrumenting a small AI service with metrics, logs, and traces, and defining its first SLO —
tying the whole week's two halves, instrumentation and reliability targets, into one small,
connected system.

This is the same instinct Session 9.6 built at the end of Week 9, aimed at a different layer of the
stack. There, the discipline was that a model existing in a registry and a model being safe to
serve are different claims, and a router had to check the second, not just the first. Here, that
same discipline holds one layer up: a service that never technically errors isn't automatically a
service that's actually working — it has to be judged on whether what it returns is actually
correct, not just on whether it returned *something*, and that judgment has to be built into the
SLO itself, as a real, budget-consuming signal, not an informal aside. The whole week's worth of
judgment calls — structured logging and the request ID, the four golden signals plus AI-specific
signals, and error-budget math applied honestly to a quality signal instead of only an availability
signal — has to show up in one small, connected tool, not five separate facts recited on a quiz.

---

## Part 1: System Design — What the Finished Build Actually Looks Like

Today's build is one small, complete simulation of observability for a minimal AI service: a
structured request log standing in for real instrumentation data, a golden-signals-plus-AI-signals
report computed from it, and a first SLO with both an availability-style SLI and a quality-based
SLI, turned into real error-budget math.

**The shape, end to end:**

- **`service_request_log.json` — a simulated structured log of requests to a small AI service,
  exactly the shape Session 10.2 argued real instrumentation needs.** Each entry has a
  `request_id`, the `model` that served it, `latency_ms`, `input_tokens` and `output_tokens`,
  `cost_usd` (captured at call time, the way 10.2 and 10.4 both argue it has to be — not
  reconstructed later from a monthly bill), `queue_depth_at_arrival` (a saturation proxy), a
  `success` flag, and — critically — a `quality_ok` flag: a quality-proxy signal captured
  independently of whether the request technically succeeded, the AI-specific signal Session 10.4
  built the whole case for.
- **`slo_config.json` — this service's first SLO.** An `availability_target` and a
  `quality_target`, each a fraction like `0.99` — two separate reliability targets, not one,
  because 10.3's error-budget math and 10.4's quality-signal argument only combine into something
  real if the quality target is a genuine, budget-consuming SLI, not an informal aside bolted onto
  an availability number.
- **One tool, `instrument_ai_service.py`, that reconciles both files into a full observability
  report.** It computes the four golden signals across the whole batch (10.1, 10.2), a per-model
  breakdown of latency percentiles, token totals, and cost (10.1's aggregation-hides-detail point,
  applied to an AI fleet), and error-budget consumption against the SLO — computed *twice*, once
  for availability and once for quality (10.3, 10.4).
- **The decision writes a full computed report, not just a printed verdict.** `observability_report.json`
  is the tool's real output — the same principle Session 9.6's `routing_log.json` and
  `team_quotas.next.json` established one week ago, now applied to an observability report instead
  of a gateway's routing decisions.

<div class="diagram">
System shape

service_request_log.json (10.2)              slo_config.json (10.3, 10.4)
  [{request_id, model, latency_ms,              {availability_target,
    input_tokens, output_tokens,                 quality_target}
    cost_usd, queue_depth_at_arrival,
    success, quality_ok}, ...]
              \                                              /
               \                                            /
                v                                          v
                        instrument_ai_service.py
                        1. compute_golden_signals    -- traffic, latency (split), errors, saturation
                        2. compute_model_breakdown    -- per-model p50/p95, tokens, cost, quality rate
                        3. compute_error_budget        -- availability SLI AND quality SLI, both real
                                  |
                                  v
                  observability_report.json
                  (the durable artifact a real dashboard would actually read)
</div>

Notice what this deliberately is, and isn't. It isn't a real observability stack — there's no real
Prometheus, no real OpenTelemetry collector, no real LLM API anywhere, and
`service_request_log.json`'s entries are simulated, not real captured telemetry. It *is* a real,
structurally complete simulation of the full instrumentation-to-error-budget chain this week's
other five sessions covered by name: structured, per-request data with a request ID as the
correlating field (10.1, 10.2), the four golden signals plus the AI-specific signals a normal
service doesn't need (10.2, 10.4), and error-budget math applied honestly to both an availability
SLI and a quality SLI (10.3, 10.4) — with incident-response judgment (10.5) sitting right behind the
question this build's own numbers raise: given a service that's perfectly available and badly
failing on quality, what actually deserves a page? Whether that tool actually embodies the week's
judgment calls — or just technically runs — is exactly what Part 3 walks through.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Two input files: <code>service_request_log.json</code> (a simulated structured log of 20 requests, split across two models) and <code>slo_config.json</code> (an availability target and a quality target).</li>
<li>One tool computes the four golden signals, a per-model breakdown, and error-budget consumption against both SLIs — then writes a full report, not just a printed verdict.</li>
<li>No real observability backend, cluster, or LLM API anywhere — this is a stdlib-only simulation, consistent with every other exercise in this course.</li>
</ul>
</div>

---

## Part 2: The Build, Step by Step

**Step 1 — Design the request log's shape before writing any aggregation logic.**
`service_request_log.json` needs `quality_ok` as a first-class field, separate from `success` — the
whole point of Session 10.4's argument is that "completed without erroring" and "was actually
correct" are different claims, and the data model has to be able to represent a request that's
`true` on one and `false` on the other.

**Step 2 — Never blend successful and failed latency into one number.** This is Session 10.2's
golden-signals argument, applied structurally: a fast failure and a slow failure are different
problems with different causes, and a single averaged latency number erases that distinction.

```python
def compute_golden_signals(requests):
    successes = [r for r in requests if r["success"]]
    failures = [r for r in requests if not r["success"]]
    # two separate averages -- never one blended number
    ...
```

**Step 3 — Group by model before computing anything, not after.** `compute_model_breakdown` has to
compute latency percentiles, token totals, cost, and quality rate *within* each model's own
requests. This is Session 10.1's aggregation-hides-detail argument made literal: a single blended
quality number across a whole fleet can hide the one model that's actually the problem.

**Step 4 — Compute the error budget identically for both SLIs, not just availability.** A
"done technically" version stops after building the availability error budget, because that's the
signal a generic web service would track. This session's whole build is proof that stopping there
would report this exact dataset as perfectly healthy, while missing that it's burning `600%` of its
quality error budget.

```python
def _budget_for_sli(total_requests, target, actual_failures):
    allowed_failures = total_requests * (1 - target)
    # ...same formula, applied to BOTH availability and quality
```

**Step 5 — Write the full computed report back out, not just print it.**
`observability_report.json` is the tool's real output — the same principle Session 9.6's
`routing_log.json` established one week ago, now applied to an observability report instead of a
gateway's routing decisions.

<details class="go-deeper">
<summary>Go Deeper: why compute the error budget twice instead of one combined "reliability score"</summary>
<p>
It would be simpler to collapse availability and quality into one blended reliability number — "this
service is 85% healthy," say, averaging the two. That collapses two genuinely different failure
modes into one: a request that errors outright (a request the caller knows failed, and can retry or
handle) is a different problem, with a different fix, from a request that returns a normal-looking
response that happens to be wrong (a failure the caller often can't even detect without a separate
quality check). Keeping the two SLIs — and their two error budgets — separate is what lets a
platform team see, precisely, that this session's build has zero availability problem and a severe
quality problem, rather than one middling number that hides which of the two is actually broken.
This is the same "different claims, kept deliberately separate" instinct Session 9.6 built for a
model registry's "registered" vs. "promoted" fields, applied one layer up: "responded" and
"responded correctly" are different claims, and conflating them into one score would make it
structurally impossible to tell which one a given incident is actually about.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Five steps: design the request log's shape with <code>quality_ok</code> as a first-class field &rarr; never blend successful and failed latency &rarr; group by model before aggregating &rarr; compute the error budget identically for both SLIs &rarr; write the full report back out.</li>
<li>A request that "succeeded" and a request that was actually correct are different claims — the SLO has to check both.</li>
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
A version of this build that only computes the availability error budget — skipping the quality SLI
entirely, on the reasoning that "error rate is what SRE has always tracked" — will run cleanly
against this session's own <code>service_request_log.json</code> and report a perfectly healthy
service: <code>100%</code> availability, <code>0%</code> of budget consumed, nothing further to
say. That report isn't just incomplete, it's actively wrong about the service's real state: <code>70%</code>
of responses failed the quality check, and <code>600%</code> of a quality error budget nobody
computed is already gone. Separately, a version of <code>compute_model_breakdown</code> that
computes one blended quality number across the whole fleet instead of grouping by model "looks"
done — the number it produces (<code>70%</code>) isn't even wrong — while silently hiding that one
model (<code>support-copilot</code>, at <code>90%</code>) is fine and the other
(<code>rag-research-agent</code>, at <code>50%</code>) is the actual, specific problem.
</div>

<div class="what-is">
<span class="label">Done well (the actual goal)</span>
The quality SLI gets the exact same error-budget treatment as availability — the same formula,
applied to a different failure definition — because 10.4's whole argument is that a quality signal
isn't optional decoration on top of a "real" availability SLI, it's an equally real, equally
budget-consuming one. Every aggregate metric — latency percentiles, token totals, cost, quality
rate — is computed *within* each model's own requests before anything gets blended across the
fleet, so a report never accidentally launders one bad model's numbers into an acceptable-looking
average. And the tool's real output is a written report an actual dashboard or paging system could
consume, not a transcript that only exists in whoever happened to be watching the terminal. The
instrumentation, the golden signals, and the SLO are treated as one connected system with a
consistent standard applied everywhere, the way Sessions 10.1 through 10.5 argued a real
observability practice has to be — not as one careful check (availability) and one skipped one
(quality) that happen to run in the same script.
</div>

<p>
The distinction that matters isn't more fields, or more dashboards — it's whether a quality signal
is actually treated as first-class, budget-consuming evidence the same way an error rate is, and
whether an aggregate number is actually computed at the right granularity to be useful, instead of
blended down to something that merely looks tidy. That's the same lesson Session 9.6 taught for a
registry's promotion status, now one layer up the stack: a build that runs without error and a
build that actually embodies the week's judgment calls are not the same claim, and only one of them
is actually done.
</p>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Skipping the quality SLI (or treating it as optional) produces a report that's not just incomplete but actively misleading — this session's own data looks perfectly healthy on availability alone.</li>
<li>A "done technically" breakdown blends quality across the whole fleet; a "done well" one computes it per model, so the specific problem model is visible, not averaged away.</li>
<li>Instrumentation, golden signals, and the SLO are one connected system applying a consistent standard everywhere — not one careful check and one skipped one.</li>
</ul>
</div>

---

## Part 4: Reflection — What Clicked, What's Still Fuzzy

Before Week 10's written exam, take five honest minutes to answer these for yourself:

- Could you explain, without looking back at any chapter, why a service with a `0%` error rate can
  still be badly unhealthy — not "it depends," but the actual reason `success` and `quality_ok` have
  to be tracked as separate signals with separate error budgets? If that's fuzzy, Session 10.4 is
  worth a second pass.
- When you filled in `compute_model_breakdown`, did it occur to you immediately that quality rate
  needed to be computed per model, or did you first write a version that computed one number across
  the whole batch and only noticed the problem when the per-model numbers told a different story?
- If someone handed you this exact tool and its two input files right now and asked "would you
  trust this SLO to actually catch a real quality regression the way this dataset's
  `rag-research-agent` is showing one right now," could you give a real answer — naming what you'd
  want alerted immediately versus what's fine to review at the next regular check-in?

This isn't busywork. Week 11 builds directly on top of the assumption that a service like this one
is already instrumented and already has a real SLO — because Security, Compliance, Cost & FinOps
for AI raises the next layer of this same question: once you actually know what a service is doing
and what it costs, how do you secure it, keep it compliant, and keep its cost accountable to the
teams actually driving it.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Shaky on why availability and quality need separate SLIs &rarr; Session 10.4. Shaky on the actual error-budget math &rarr; Session 10.3. Shaky on which instrumentation fields make any of this possible in the first place &rarr; Sessions 10.1 and 10.2.</li>
<li>Being able to say which of a quality regression, an availability incident, or a saturation warning deserves a loud alert versus a quiet log line is the specific skill this build builds.</li>
<li>Honest self-assessment now is cheaper than discovering a gap later.</li>
</ul>
</div>

---

## Points to Remember

- **A request that completed without erroring is not the same claim as a request that was actually
  correct.** `success` and `quality_ok` are tracked as separate fields with separate error budgets
  — a service can be perfectly available and badly failing on quality at the same time, and this
  session's own dataset is built to prove it.
- **Latency is tracked separately for successful and failed requests, never blended.** A fast
  failure and a slow failure are different problems — `compute_golden_signals` has to return `None`
  for `latency_failed_avg_ms` rather than crash or default to `0` when a batch happens to have zero
  failures, exactly as this session's data does.
- **Every aggregate metric is computed per model before it's ever blended across the fleet.**
  `compute_model_breakdown` groups by `model` first — a single blended quality number
  (`70%`) can hide that one model (`50%`) is the actual problem while another (`90%`) is fine.
- **The error budget is computed identically for both SLIs — availability and quality — via one
  shared formula.** A quality signal isn't optional decoration on an availability number; it's an
  equally real, equally budget-consuming SLI, and this session's own numbers show it can be the one
  that's actually in trouble while availability looks perfect.
- **This build reuses every earlier session's rules as one connected system, not five separate
  facts.** The three pillars and the debugging flow they enable explain why structured, correlated
  data matters at all (10.1); the request ID and the golden signals explain what actually gets
  captured (10.2); error-budget math explains how a target becomes a real, spendable number (10.3);
  AI-specific signals explain why quality and per-model cost need their own tracking (10.4); and
  incident-response judgment explains what to actually do once a number like `600%` shows up on a
  dashboard (10.5).

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-10/session-10.6-quiz.md`](../../assessments/quizzes/week-10/session-10.6-quiz.md) · Answer key: [`assessments/answer-keys/week-10/session-10.6-quiz-answers.md`](../../assessments/answer-keys/week-10/session-10.6-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk me through how you'd design a first SLO for a small AI service — what does the
   instrumentation layer actually need to capture, what does the SLO itself need to define, and why
   would an availability-only SLO not be enough?"*
2. *"A service reports a `0%` error rate but a teammate says it's still unhealthy. How would you
   design a signal that could actually catch that, and how would you turn it into something with
   the same rigor as an availability SLI — a real error budget, not just an informal aside?"*
3. *"Your observability report computes the right quality rate for the whole service, but nobody
   can tell which model is actually causing it. What's actually wrong with the implementation?"*
4. *"Design the two SLIs a small AI service's first SLO should have — what are they, and what's
   the actual difference between a request that fails the availability SLI versus one that fails
   the quality SLI?"*
5. *"If you had to pick exactly one signal — an availability breach, a quality-budget breach, or a
   saturation warning — to page a human immediately versus just logging it, which would you pick,
   and why not the others?"*

The full Week 10 written exam, covering all six sessions, is in [`assessments/written-exams/week-10-exam.md`](../../assessments/written-exams/week-10-exam.md).

---

## Core path — guided activity

Build the full `instrument_ai_service.py` described in Part 1 — implement `compute_golden_signals`,
`compute_model_breakdown`, and `compute_error_budget` — then run it against the provided
`service_request_log.json` + `slo_config.json`, and confirm your printed report and
`observability_report.json` match the reference solution exactly: `100%` availability (`0%` of
budget consumed) alongside `70%` quality (`600%` of budget consumed), with `support-copilot` at a
`90%` quality rate against `rag-research-agent` at just `50%`. Full starter structure:
[`codebase/exercises/week-10/session-10.6/`](../../codebase/exercises/week-10/session-10.6/).

## Pro path — extended challenge

Extend `instrument_ai_service.py` with one additional, genuinely useful signal of your own design —
for instance, a per-model cost-per-request average, or a rolling window that recomputes the error
budget over just the most recent N requests instead of the whole batch, so a recent regression isn't
diluted by a longer healthy history. Then write a short paragraph, from an on-call SRE's seat, on
whether you'd page a human immediately for this dataset's quality-budget breach or let it wait for
the next business-hours review — the same required-vs-advisory line Sessions 1.6 through 9.6 have
each raised, now applied to a quality SLI's error budget.

## What's next

**Week 10's written exam** covers all six sessions — the three pillars, real instrumentation, SLOs
and error budgets, observability for AI systems specifically, incident response and chaos
engineering, and this session's synthesis build. Week 11 picks up with Security, Compliance, Cost &
FinOps for AI, building directly on the assumption that a service like the one built today is
already instrumented and already has a real SLO — and asking what it actually takes to secure it,
keep it compliant, and keep its cost honestly attributed to the teams actually driving it.
