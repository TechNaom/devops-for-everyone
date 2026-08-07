# Session 12.6: Week 12 Lab — Mini Build Day

**Week:** 12 — MLOps/LLMOps Deep Dive
**Format:** Live build session + self-paced extension + quiz
**Reading time:** ~15 minutes (this session is mostly building, not reading)

---

## Why this chapter exists

Five sessions in, Week 12 built the whole discipline of running a model's lifecycle as real
infrastructure instead of a one-off script: a model registry with real lineage, so a promotion needs
a traceable dataset version, base model, and training run behind it — not a guess about what's
actually running (Session 12.1); RAG and agent infrastructure treated as its own operational
surface, where index freshness and tool-call bounding are infra-layer jobs, not hopes about model
behavior (Session 12.2); a fine-tuning pipeline with a real eval gate and rollback plan, built around
a worked incident where an aggregate accuracy number said "promote" while one hidden subcategory said
"don't," and the aggregate won because nobody built a gate that could hear the subcategory (Session
12.3); evaluation itself treated as first-class infrastructure that can go stale or carry its own
blind spots, and has to be caught rather than assumed away (Session 12.4); and model retirement and
deprecation, the lifecycle's other end, where "retired on paper" and "actually decommissioned" turn
out to be two different claims (Session 12.5). Today, none of that is new information. Today is
about proving to yourself that it connects, by building a mini LLMOps pipeline that takes a candidate
fine-tune run through a real eval gate, a real canary gate, and a final promotion decision — the
exact chain 12.1 through 12.5 each built one link of, now wired together end to end.

This is the same instinct Session 11.6 built at the end of Week 11, aimed at a different layer of
the stack. There, the discipline was that a shared GPU cluster that's "within budget on average"
isn't automatically a cluster anyone can actually account for — a real cost-attribution system has
to check whether every dollar of spend can be tied to a team, not just whether the total looks
reasonable, and unattributed spend has to be a sized, flaggable finding, not a rounding error
silently dropped from the report. Here, that same discipline holds one layer up, on a fine-tune
promotion instead of a cost report: a canary rollout that looks healthy "on average" isn't
automatically a rollout safe to promote — a real promotion pipeline has to check whether every
segment of live traffic is actually being served within policy, not just whether the blended number
looks reasonable, and a single segment's breach has to block the whole promotion, not get averaged
away. The whole week's worth of judgment calls — registry discipline, infra-layer operational rigor,
a real eval gate, evaluation-as-infrastructure, and honest retirement — has to show up in one small,
connected tool, not five separate facts recited on a quiz.

---

## Part 1: System Design — What the Finished Build Actually Looks Like

Today's build is one small, complete simulation of an LLMOps promotion pipeline: a candidate
fine-tune run's metadata, an eval gate that checks every suite (not just the aggregate), a canary
gate that checks both the blended traffic-wide number and every individual segment, and — the
session's central point — a final promotion decision that can't be reached by skipping either gate's
real work.

**The shape, end to end:**

- **`finetune_run.json` — the candidate fine-tune run's registry entry.** `run_id`, `base_model`,
  `dataset_version`, `candidate_model_id`, `champion_model_id`, `trained_at` — the real lineage
  Session 12.1 argued a promotion needs, not a guess about what's currently running.
- **`eval_results.json` — candidate vs. champion scores across several named suites, each with an
  `is_critical` flag.** This file is self-contained for this session — you don't need to have done
  12.3's exercise to work through it — but it reuses the same shape and spirit: one critical suite
  regresses just enough to be a real signal, while every other suite (and any naive aggregate) looks
  fine, the same "aggregation hides a critical regression" pattern 12.3 built, illustrated with a
  fresh dataset and a fresh company.
- **`canary_metrics.json` — per-segment metrics for the candidate after it clears the eval gate.**
  Segments here are by region; each carries `request_count`, `error_rate_pct`, `latency_p99_ms`,
  `cost_per_request_usd`, and the champion's own baseline for comparison. Designed so the blended,
  traffic-weighted aggregate looks entirely healthy while one specific segment is quietly breaching
  a real threshold — the exact same "never blend without a breakdown" discipline Session 11.6 built
  for team-then-service cost, now applied to canary-then-segment reliability.
- **`promotion_policy.json` — every threshold the pipeline checks against.** Eval-gate regression
  tolerances (critical vs. non-critical, mirroring 12.3), canary thresholds at *both* the blended-
  aggregate level and the individual-segment level (both have to be checked — this is the crux), and
  a minimum canary duration and sample size before a promotion decision is even allowed to be made.
- **One tool, `llmops_pipeline.py`, that reconciles all four files into a full promotion report.**
  It computes the eval gate's verdict (`evaluate_eval_gate`), the canary gate's verdict
  (`evaluate_canary_gate`, checking both the aggregate and every segment), and a final
  `PROMOTE`/`HOLD`/`ROLLBACK` decision with a full reasoning trail (`decide_promotion`) — then writes
  the full computed report to `llmops_pipeline_report.json`, the same durable-artifact principle
  Session 9.6's `routing_log.json`, Session 10.6's `observability_report.json`, and Session 11.6's
  `cost_attribution_report.json` established in the three weeks before this one.

<div class="diagram">
System shape

finetune_run.json (12.1)      eval_results.json (12.3/12.4)     canary_metrics.json (12.2/11.6)   promotion_policy.json
  {run_id, base_model,          {suites: [{suite_name,             {segments: [{segment,              {eval_gate: {...},
   dataset_version,               is_critical, candidate_score,      request_count, error_rate_pct,     canary_gate: {
   candidate_model_id,            champion_score}, ...]}              latency_p99_ms,                     aggregate_thresholds,
   champion_model_id,                                                 cost_per_request_usd,                segment_thresholds}}
   trained_at}                                                        champion_baseline}, ...]}
              \                          |                                    |                              /
               \                         |                                    |                             /
                v                        v                                    v                            v
                                        llmops_pipeline.py
                        1. evaluate_eval_gate     -- every suite vs. its tolerance, critical suites block regardless of aggregate
                        2. evaluate_canary_gate   -- blended aggregate AND every segment, both checked, either can block
                        3. decide_promotion       -- PROMOTE / HOLD / ROLLBACK, with a full reasoning trail
                                  |
                                  v
                  llmops_pipeline_report.json
                  (the durable artifact a real release process would actually read)
</div>

Notice what this deliberately is, and isn't. It isn't a real training pipeline, eval harness, or
canary traffic router — there's no real fine-tuning job anywhere, no real eval suite executing
against a candidate model, no real load balancer splitting live traffic across segments, and all four
input files are simulated, not captured from a real deployment. It *is* a real, structurally complete
simulation of the full trigger-to-decision chain this week's other five sessions built the argument
for: a registry entry with real lineage instead of a guess (12.1), infra-layer operational rigor
applied to a canary rollout the same way it applies to RAG freshness or agent tool-scoping (12.2), an
eval gate that can't be satisfied by a healthy aggregate alone (12.3), evaluation results treated as
something to check rather than trust blindly (12.4), and a final decision that's honest about the
difference between "never promoted" and "promoted, then pulled back" (12.5). Whether this build
actually embodies the week's judgment calls — or just technically runs — is exactly what Part 3
walks through.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Four input files: <code>finetune_run.json</code> (the candidate's registry entry), <code>eval_results.json</code> (per-suite candidate vs. champion scores), <code>canary_metrics.json</code> (per-segment live traffic metrics), and <code>promotion_policy.json</code> (every threshold, at both the aggregate and segment level).</li>
<li>One tool computes an eval gate verdict, a canary gate verdict (checking both the blended aggregate and every segment), and a final PROMOTE/HOLD/ROLLBACK decision with a full reasoning trail — then writes a full report, not just a printed verdict.</li>
<li>No real training job, eval harness, or traffic router anywhere — a stdlib-only simulation, consistent with every other exercise in this course.</li>
</ul>
</div>

---

## Part 2: The Build, Step by Step

**Step 1 — Design the eval gate to never compute a single blended "overall" score.** This is
Session 12.3's central point, applied directly: an aggregate accuracy number is exactly the kind of
number that can hide a critical-suite regression underneath a healthy-looking average, so the gate
checks every suite against its own tolerance instead of ever collapsing them into one number first.

```python
def evaluate_eval_gate(eval_results, promotion_policy):
    for suite in eval_results["suites"]:
        regression_pct = (suite["champion_score"] - suite["candidate_score"]) * 100
        # compare against the CRITICAL tolerance if is_critical, else non-critical
        # verdict is BLOCK if ANY suite breaches -- never average suites together first
        ...
```

**Step 2 — Gate the canary decision on data sufficiency before checking any threshold.** A canary
that hasn't run long enough, or hasn't seen enough traffic yet, can't produce a trustworthy verdict
in either direction — returning `INSUFFICIENT_DATA` up front is the same "don't decide on incomplete
evidence" discipline Session 12.4 argued an eval suite has to apply to itself.

**Step 3 — Compute the blended aggregate, then check every individual segment separately, and let
either one block.** This is the step a "done technically" version skips: it's tempting to compute one
traffic-weighted number and call the canary gate done, the same trap Session 11.6 built for
per-service cost, now applied to per-segment reliability.

```python
def evaluate_canary_gate(canary_metrics, promotion_policy):
    # Step A: gate on min_canary_duration_hours / min_total_requests first
    # Step B: compute the request-count-weighted aggregate, check it
    # Step C: check EVERY segment individually against segment_thresholds --
    #         never skip this just because the aggregate looks fine
    ...
```

**Step 4 — Treat a canary-gate block and an eval-gate block as genuinely different outcomes.** An
eval-gate block means the candidate never reaches canary traffic at all (`HOLD`); a canary-gate block
means it's already live and needs to be pulled back (`ROLLBACK`) — the same "retired on paper vs.
actually decommissioned" honesty Session 12.5 argued the other end of a model's lifecycle needs.

**Step 5 — Write the full computed report back out, not just print it.**
`llmops_pipeline_report.json` is the tool's real output — the same principle Session 9.6's
`routing_log.json`, Session 10.6's `observability_report.json`, and Session 11.6's
`cost_attribution_report.json` established in the three prior weeks, now applied to a promotion
decision instead of a routing decision, an observability snapshot, or a cost report.

<details class="go-deeper">
<summary>Go Deeper: why check the aggregate AND every segment, instead of picking one</summary>
<p>
It would be simpler to check only the blended aggregate — one number, one threshold, one comparison,
and the canary gate would still "run" and still produce a clean PASS or BLOCK. That's exactly the
trap: on this session's own data, the blended aggregate genuinely is healthy — error rate, p99
latency, and cost per request all sit comfortably under their aggregate ceilings — while the
<code>eu-enterprise</code> segment, carrying under 13% of total canary traffic, is serving p99
latency <code>350ms</code> over its own policy ceiling on every single request in that segment. A
pipeline that only checks the aggregate would promote this candidate, and the first anyone would hear
about the regression is a complaint from actual <code>eu-enterprise</code> customers, after the
candidate is already fully live. Checking every segment isn't an optional enhancement layered on top
of the aggregate check — on this dataset, it's the only check that catches the regression at all,
the same way Session 11.6's per-service cost breakdown was the only computation that could have
surfaced <code>candidate-generation-batch</code> as <code>recommendations</code>' real cost driver
instead of just a symptom.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Five steps: never compute a single blended eval score &rarr; gate the canary decision on data sufficiency first &rarr; compute the aggregate, then check every segment separately, either can block &rarr; treat an eval-gate block and a canary-gate block as genuinely different outcomes (HOLD vs. ROLLBACK) &rarr; write the full report back out.</li>
<li>An aggregate that looks healthy is not sufficient evidence to promote — every segment has to clear its own threshold too.</li>
<li>The tool's real output is a full computed report with a traceable reasoning trail, not a printed verdict.</li>
</ul>
</div>

---

## Part 3: "Done Well" vs. "Done Technically"

It's entirely possible to write a tool that reads all four files, prints a plausible-looking report,
and technically "runs" — while still missing the actual judgment calls this week spent five sessions
building.

<div class="what-is">
<span class="label">Done technically (passes, but misses the point)</span>
A version of <code>evaluate_canary_gate</code> that only checks the blended, request-count-weighted
aggregate — on the reasoning that "if the overall traffic looks healthy, the candidate is healthy" —
will run cleanly against this session's own data and report a clean <code>PASS</code>: aggregate
error rate at <code>0.44%</code> (well under a <code>1.0%</code> ceiling), aggregate p99 latency at
<code>907.1ms</code> (under a <code>950ms</code> ceiling, <code>42.9ms</code> of apparent headroom),
aggregate cost per request at <code>$0.0185</code> (under <code>$0.021</code>). That verdict would
promote the candidate. It's also wrong: the <code>eu-enterprise</code> segment's p99 latency is
<code>1,250ms</code> against its own, tighter <code>900ms</code> policy ceiling — <code>350ms</code>
over, on every single request served to that segment — while the blended aggregate that "cleared" the
whole rollout was only ever <code>907.1ms</code>, comfortably under its own ceiling and giving no
hint that anything underneath it was wrong. A single small segment (under 13% of total canary
traffic) breaching badly gets entirely absorbed into three much larger, much healthier segments the
moment everything is blended into one number.
</div>

<div class="what-is">
<span class="label">Done well (the actual goal)</span>
Every individual segment gets checked against its own threshold as a first-class step, not an
afterthought layered on top of an aggregate check that already decided the answer. The gate can be
blocked by the aggregate, or by any single segment, or both — there's no code path where a segment
breach gets silently absorbed because the blended number happened to look fine. And the final
decision distinguishes a candidate that never reached traffic (<code>HOLD</code>, from an eval-gate
block) from one that's already live and needs to be pulled back (<code>ROLLBACK</code>, from a
canary-gate block) — because those are different operational realities with different urgency, not
two flavors of the same "no." Eval gate, canary gate, and the final decision are treated as one
connected system with a consistent standard applied everywhere, the way Session 12.3 argued a real
promotion gate has to be — not a careful aggregate check and one silently skipped per-segment
breakdown.
</div>

<p>
The distinction that matters isn't more fields, or a fancier dashboard — it's whether every segment
of real, live traffic is actually checked against its own threshold, instead of blended down to
something that merely looks tidy. That's the same lesson Session 11.6 taught for a per-service cost
breakdown a "done technically" build would have skipped entirely, now one layer further into the
model lifecycle: a build that runs without error and a build that actually embodies the week's
judgment calls are not the same claim, and only one of them is actually done.
</p>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Checking only the blended canary aggregate produces a clean-looking PASS that's actively wrong — this session's own data has a real, sizable segment-level breach that would be entirely invisible.</li>
<li>A "done technically" canary gate treats the aggregate as sufficient; a "done well" one checks every segment as a first-class, independent gate.</li>
<li>HOLD and ROLLBACK are genuinely different outcomes — a candidate that never reached traffic versus one that did and needs to be pulled back — not two labels for the same "no."</li>
</ul>
</div>

---

## Part 4: Reflection — What Clicked, What's Still Fuzzy

Take five honest minutes to answer these for yourself:

- Could you explain, without looking back at any chapter, why a canary rollout with a healthy blended
  aggregate can still have a real regression live in production — not "it depends," but the actual
  reason every segment has to be checked against its own threshold rather than trusted because the
  overall number looks fine? If that's fuzzy, Session 11.6's Part 3 (the per-service cost version of
  the same argument) is worth a second pass.
- When you filled in `evaluate_canary_gate`, did it occur to you immediately that the per-segment
  check needed to happen independently of the aggregate check, or did you first write a version that
  only computed the blended number and only noticed the problem when `eu-enterprise` turned out to be
  the actual story?
- If someone handed you this exact tool and its four input files right now and asked "would you
  trust this pipeline to actually catch the next candidate that's healthy everywhere except one
  segment," could you give a real answer — naming what you'd want to alert on immediately (a
  canary-gate block, live and needing rollback) versus what's fine to review at the next regular
  release check-in (an eval-gate hold, never having reached traffic at all)?

This isn't busywork. Week 12's material closes here. Week 13 turns to the Capstone, Case Studies &
Career Prep — building on the assumption that a model's whole lifecycle, from registry entry through
fine-tuning, evaluation, canary, and eventual retirement, is something you can now reason about as
one connected system, the same way Week 12 assumed Week 11's security, secrets, supply-chain, and
cost-accountability discipline was already in place underneath it.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Shaky on why a healthy aggregate isn't sufficient evidence to promote &rarr; Session 11.6's Part 3. Shaky on why an aggregate accuracy number can hide a critical regression &rarr; Session 12.3. Shaky on why evaluation results themselves need to be checked, not trusted &rarr; Session 12.4.</li>
<li>Being able to say which of an eval-gate block, a canary-gate block, or a comfortably-passing pipeline deserves an immediate page versus a routine review is the specific skill this build builds.</li>
<li>Honest self-assessment now is cheaper than discovering a gap later.</li>
</ul>
</div>

---

## Points to Remember

- **An eval gate that computes a single blended score can hide a critical-suite regression under a
  healthy-looking average.** `evaluate_eval_gate` never computes one — it checks every suite against
  its own tolerance, and a critical-suite breach blocks regardless of what any other suite says.
- **A canary gate has to check both the blended aggregate and every individual segment — either can
  block, and neither substitutes for the other.** On this session's own data, the aggregate alone
  would have wrongly said `PASS` while `eu-enterprise` was breaching its own threshold by `350ms`.
- **A canary that hasn't run long enough or seen enough traffic can't produce a trustworthy verdict
  in either direction.** `evaluate_canary_gate` checks data sufficiency first and returns
  `INSUFFICIENT_DATA` rather than forcing a premature `PASS` or `BLOCK`.
- **`HOLD` and `ROLLBACK` are genuinely different outcomes, not two flavors of "no."** An eval-gate
  block means the candidate never reached live traffic (`HOLD`); a canary-gate block means it did,
  and needs to be pulled back (`ROLLBACK`) — the same "retired on paper vs. actually decommissioned"
  honesty Session 12.5 built for the lifecycle's other end.
- **This build reuses every earlier session's rules as one connected system, not five separate
  facts.** Registry lineage explains why the candidate has a traceable record at all (12.1);
  infra-layer operational rigor explains why a canary rollout gets the same discipline as RAG
  freshness or agent tool-scoping (12.2); the eval gate's per-suite check is 12.3's central argument
  made concrete; evaluation-as-infrastructure explains why eval results get checked rather than
  trusted blindly (12.4); and the HOLD-vs-ROLLBACK distinction is 12.5's honesty about lifecycle
  state, applied to a live promotion decision instead of a retirement claim (12.5).

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-12/session-12.6-quiz.md`](../../assessments/quizzes/week-12/session-12.6-quiz.md) · Answer key: [`assessments/answer-keys/week-12/session-12.6-quiz-answers.md`](../../assessments/answer-keys/week-12/session-12.6-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk me through how you'd design a promotion pipeline for a fine-tuned model — what does the
   eval gate need to check, what does the canary gate need to check, and why would checking only a
   blended canary aggregate not be enough?"*
2. *"A candidate's canary rollout looks healthy in every aggregate metric, but a teammate says
   there's still a real regression live in production. What would you check, and how would you turn
   'something feels off in one region' into something with the same rigor as an aggregate threshold
   check — a real, sized, per-segment comparison, not just an informal hunch?"*
3. *"Your promotion pipeline reports the right blended canary numbers, but a specific customer
   segment keeps having a bad experience nobody predicted. What's actually wrong with the
   implementation?"*
4. *"Design the two gates this session's pipeline needs to pass before a promotion — what does each
   one check, and what's the actual difference between a candidate that gets held at the eval gate
   and one that clears eval, gets deployed to canary, and then has to be rolled back?"*
5. *"If you had to pick exactly one signal — an eval-gate critical-suite regression, a canary
   aggregate breach, or a single-segment canary breach — to page a human immediately versus log for
   the next release review, which would you pick, and why not the others?"*

---

## Core path — guided activity

Build the full `llmops_pipeline.py` described in Part 1 — implement `evaluate_eval_gate`,
`evaluate_canary_gate`, and `decide_promotion` — then run it against the provided
`finetune_run.json` + `eval_results.json` + `canary_metrics.json` + `promotion_policy.json`, and
confirm your printed report and `llmops_pipeline_report.json` match the reference solution exactly:
eval gate `PASS` (no suite breaches its tolerance), canary gate `BLOCK` (a healthy `907.1ms`
blended aggregate against a `950ms` ceiling, alongside the `eu-enterprise` segment alone at
`1,250ms` against its own `900ms` ceiling — `350ms` over, entirely invisible in the aggregate), and
a final decision of `ROLLBACK`. Full starter structure:
[`codebase/exercises/week-12/session-12.6/`](../../codebase/exercises/week-12/session-12.6/).

## Pro path — extended challenge

Extend `llmops_pipeline.py` with one additional, genuinely useful signal of your own design — for
instance, a per-segment cost-delta-from-champion-baseline check (using each segment's own
`champion_baseline` to catch a *relative* regression even when the absolute number is still under
the policy ceiling), or a "near-miss" flag on any suite or segment that passed its gate but used more
than 80% of its available tolerance — a genuinely useful early-warning signal distinct from an
outright breach. Then write a short paragraph, from an on-call LLMOps reviewer's seat, on whether
`eu-enterprise`'s breach should trigger an automatic rollback with no human in the loop, or a page
for a human decision — the same required-vs-advisory line Sessions 1.6 through 11.6 have each
raised, now applied to a live canary rollout.

## What's next

Week 12's material closes here — five sessions building the model lifecycle's real infrastructure,
end to end, plus today's synthesis build wiring a registry entry, an eval gate, a canary gate, and a
promotion decision into one connected pipeline. Week 13 is the program's capstone: Capstone Kickoff,
real-world case studies, capstone build days, mock technical and system-design interviews, and a
final demo day — the point where everything from Weeks 1 through 12 gets applied to one project you
build and defend yourself.
