# Session 8.6: Week 8 Lab — Mini Build Day

**Week:** 8 — Continuous Delivery & GitOps
**Format:** Live build session + self-paced extension + quiz
**Reading time:** ~15 minutes (this session is mostly building, not reading)

---

## Why this chapter exists

Five sessions in, Week 8 built the whole discipline of treating a deployment as something you
declare and reconcile, not something you push and hope: where CI's job actually ends and CD's
begins, and why a release-readiness gate — ALLOW, BLOCK, or NEEDS_APPROVAL — has to be a
structural decision, not a Slack message someone remembers to send (Session 8.1); the real
trade-offs between blue-green, canary, and rolling deployments, and why "which strategy" is a
question with a different right answer depending on what a service can tolerate (Session 8.2); why
Git, not a cluster, has to be the single declared source of truth, and what "reconciliation" — the
loop that diffs declared state against observed state and acts on the difference — actually means
(Session 8.3); how ArgoCD and Flux perform that exact reconciliation for real, including sync
policies, health checks, and the gap between "applied without error" and "actually working"
(Session 8.4); and how progressive delivery for a model specifically adds one more real constraint
on top of all of that — a canary's metrics can't be trusted until its sample size is large enough,
whether they happen to look good or bad (Session 8.5). Today, none of that is new information.
Today is about proving to yourself that it connects, by building one small, complete GitOps-managed
canary rollout for a toy service running two versions side by side — a declared desired state, a
simulated observed-metrics feed, and one Python controller that reconciles the two into a real
promote/hold/rollback/advance decision, and writes that decision back as the next version of the
desired-state file itself.

This is the same instinct Session 7.6 built at the end of Week 7, aimed at a different layer of the
stack. There, the discipline was "a module and its call sites are only as trustworthy as a
mechanical check of their contract, not a confident skim of clean-looking HCL." Here, that same
discipline holds one layer up: a canary rollout that looks like it's "working" — requests are being
served, nothing's crashing — can still be quietly regressing in exactly the way infrastructure
health checks can't see, and can still be judged on a sample too small to mean anything either way.
The whole week's worth of judgment calls — CI vs. CD, deployment strategy, declared-vs-observed
reconciliation, and promote/hold/rollback gated on trust in the signal — has to show up in one
small, connected tool, not five separate facts recited on a quiz.

---

## Part 1: System Design — What the Finished Build Looks Like

Today's build is one small, complete simulation of a GitOps-managed canary rollout for a toy
service, `checkout-api`, running two versions side by side — `v1` (currently stable) and `v2`
(the canary being rolled out).

**The shape, end to end:**

- **`desired_state.json` — the DECLARED state, exactly as Git says it should be.** `service`,
  `stable_version`, `canary_version`, `canary_traffic_pct` (what percent of traffic the canary is
  declared to be receiving right now), `ramp_steps` (the promotion path — `[5, 25, 100]`), and
  `status`. This is Session 8.3's "declared state lives in Git" principle, made concrete as one
  small file instead of an abstract idea.
- **`observed_metrics.json` — simulated OBSERVED reality for the canary's traffic slice.** No real
  cluster, no real traffic-splitting proxy, no real metrics backend — just a JSON file standing in
  for what a real observability stack would report: `observed.sample_size`, `observed.error_rate`,
  `observed.eval_score`, plus the stable version's own `baseline` numbers for comparison, and the
  `thresholds` that define "good enough" (`min_sample_size`, `max_error_rate`, `min_eval_score`).
- **One controller, `gitops_canary_controller.py`, that reconciles the two.** It reads both files,
  decides whether the observed sample is even large enough to trust before looking at anything
  else (Session 8.5's core judgment call, generalized past models specifically), and then decides
  exactly one of four actions: `ADVANCE` (move to the next ramp step), `HOLD` (sample too small,
  wait), `ROLLBACK` (thresholds breached, revert to 100% stable), or `PROMOTE` (healthy at the
  ramp's final step — the canary becomes the new stable version).
- **The decision writes an updated `desired_state.json`-shaped file, not just a printed verdict.**
  This is the detail that turns the tool from a report generator into an actual GitOps controller:
  in a real ArgoCD/Flux setup, a reconciliation decision *is* the next commit to the file Git treats
  as authoritative. A tool that only prints "ADVANCE to 25%" and stops has thrown away the one
  artifact that actually matters.

<div class="diagram">
System shape

desired_state.json (DECLARED -- what Git says)      observed_metrics.json (OBSERVED -- simulated live signal)
  service: "checkout-api"                              service: "checkout-api"
  stable_version: "v1"                                 canary_version: "v2"
  canary_version: "v2"                                 baseline: { error_rate, eval_score }
  canary_traffic_pct: 5                                thresholds: { min_sample_size,
  ramp_steps: [5, 25, 100]                                           max_error_rate, min_eval_score }
  status: "canarying"                                  observed: { sample_size, error_rate, eval_score }
              \                                                /
               \                                              /
                v                                            v
                    gitops_canary_controller.py
                    1. evaluate_health_signal    -- trusted? (sample size)  healthy? (thresholds)
                    2. decide_reconciliation_action -- ADVANCE / HOLD / ROLLBACK / PROMOTE
                    3. build_next_desired_state  -- the NEXT desired_state.json, not just a printout
                              |
                              v
                    desired_state.next.json  (the next commit a real GitOps repo would receive)
</div>

Notice what this deliberately is, and isn't. It isn't a real GitOps deployment — there's no real
Git repository being watched, no real ArgoCD Application syncing anything, no real
traffic-splitting proxy actually routing 5% of requests to `v2`, and `observed_metrics.json`'s
numbers are simulated, not pulled from a real metrics backend. It *is* a real, structurally
complete simulation of the full reconciliation loop this week's other five sessions covered by
name: a declared desired state (8.3), a canary rollout with a real promotion path (8.2), a
gate-shaped decision with clear reasons (8.1), the exact ArgoCD/Flux-style "declared vs. observed,
reconciled by a controller" shape (8.4), and 8.5's sample-size-before-trusting-a-signal judgment,
applied to any two-version service instead of a model specifically. Whether that reconciliation
logic actually embodies the week's judgment calls — or just technically runs — is exactly what
Part 3 walks through.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Two input files: <code>desired_state.json</code> (declared, from Git) and <code>observed_metrics.json</code> (observed, simulated live signal).</li>
<li>One controller decides ADVANCE / HOLD / ROLLBACK / PROMOTE and writes the decision back as an updated desired-state file.</li>
<li>No real cluster or ArgoCD anywhere — this is a stdlib-only simulation, consistent with every other exercise in this course.</li>
</ul>
</div>

---

## Part 2: The Build, Step by Step

**Step 1 — Design the two input files' shapes before writing any reconciliation logic.**
`desired_state.json` needs exactly enough fields to represent "what Git currently declares":
which version is stable, which is canary, the current traffic split, and the ramp path. It
deliberately does *not* contain any metrics — metrics are observed reality, and mixing the two into
one file would blur the exact distinction Session 8.3 spent a whole session establishing.

**Step 2 — Check sample size before anything else, and mean it.** This is Session 8.5's judgment
call, applied generically: a canary's `sample_size` has to clear `thresholds["min_sample_size"]`
before its `error_rate` or `eval_score` gets looked at at all. A 47-request sample that happens to
look perfect isn't evidence of health — it's evidence of not enough data, full stop, in either
direction.

```python
def evaluate_health_signal(observed_metrics):
    observed = observed_metrics["observed"]
    thresholds = observed_metrics["thresholds"]

    if observed["sample_size"] < thresholds["min_sample_size"]:
        return False, False, ["sample size too small to trust either way"]

    # only now do error_rate and eval_score get checked
    ...
```

**Step 3 — Turn the health signal into one of four actions, using the declared ramp as the
promotion path.** `HOLD` and `ROLLBACK` are direct consequences of `evaluate_health_signal`'s
verdict. The interesting case is deciding between `ADVANCE` and `PROMOTE`: if the next step in
`ramp_steps` above the current traffic percentage is `100`, that's not "advance to 100%," it's
`PROMOTE` — a distinct action, because promoting to 100% means the canary *becomes* the new
stable version, not just "the traffic split changed again."

**Step 4 — Write the decision back as an updated desired-state file, not just a printed line.**
This is the step that's easy to skip and is the actual point of the exercise. `ADVANCE` bumps
`canary_traffic_pct`. `PROMOTE` sets `stable_version` to the old `canary_version`, clears
`canary_version`, and sets `canary_traffic_pct` to 100. `ROLLBACK` sets `canary_traffic_pct` to 0
and `status` to `"rolled_back"` — but deliberately leaves `canary_version` in the file, because a
rolled-back canary is still a fact worth keeping visible in Git history, not silently erasing it.

```python
if action == "ROLLBACK":
    next_state["canary_traffic_pct"] = 0
    next_state["status"] = "rolled_back"
    # canary_version is deliberately NOT cleared here.
```

**Step 5 — Refuse to reconcile mismatched inputs.** If `desired_state.json` and
`observed_metrics.json` disagree about which service or which canary version they're describing,
the controller has to refuse outright rather than silently reconciling metrics against the wrong
declared state — a mismatch here is a worse failure mode than no data at all.

<details class="go-deeper">
<summary>Go Deeper: why the tool writes a NEW file instead of overwriting the input</summary>
<p>
The controller writes its decision to <code>desired_state.next.json</code> by default, rather than
overwriting <code>desired_state.json</code> directly. In a real GitOps setup, this maps to a real
workflow step: the reconciliation decision becomes a proposed commit — possibly auto-merged for a
low-risk action like <code>ADVANCE</code>, possibly requiring a human's sign-off for something as
consequential as <code>ROLLBACK</code> or <code>PROMOTE</code> — not something that silently
mutates the source-of-truth file in place with no review step at all. Whether that decision should
be fully automated or require a human in the loop is exactly the same required-vs-advisory
question this program has asked about every other gate since Session 1.6.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Sample size is checked first and short-circuits everything else — 8.5's rule, generalized.</li>
<li><code>PROMOTE</code> is a distinct action from <code>ADVANCE</code>, not just "advance to 100%" — it actually retires the old stable version.</li>
<li>The controller's real output is an updated desired-state file, not a printed verdict.</li>
</ul>
</div>

---

## Part 3: "Done Well" vs. "Done Technically"

It's entirely possible to write a controller that reads both files, prints a plausible-looking
decision, and technically "runs" — while still missing the actual judgment calls this week spent
five sessions building.

<div class="what-is">
<span class="label">Done technically (passes, but misses the point)</span>
A version of <code>evaluate_health_signal</code> that checks <code>error_rate</code> and
<code>eval_score</code> directly, with no sample-size gate at all, will "work" on most test files —
it produces a decision, the decision often happens to be correct, and nothing about running it
throws an error. But hand it <code>observed_metrics_low_sample.json</code> — 47 requests, a 0%
error rate, a 0.97 eval score — and it confidently returns <code>ADVANCE</code>, treating a
statistically meaningless sample as proof of health. Separately, a version of
<code>build_next_desired_state</code> that just bumps <code>canary_traffic_pct</code> to 100 on a
<code>PROMOTE</code> without also updating <code>stable_version</code> and clearing
<code>canary_version</code> "looks" done — the traffic number is right — while leaving the file
internally contradictory: canary at 100% traffic, but still declared to be a canary, with no
stable version reflecting what's actually serving everyone now.
</div>

<div class="what-is">
<span class="label">Done well (the actual goal)</span>
Sample size gets checked, and trusted, before <em>anything</em> else is evaluated — not as an
extra nice-to-have check bolted onto the quality checks, but as the first, short-circuiting
question, exactly mirroring the reasoning Session 8.5 built for model rollouts specifically,
generalized to any two-version service. And the desired-state file that comes out the other end is
actually internally consistent for every action: a <code>PROMOTE</code> genuinely retires the old
stable version and the canary designation both; a <code>ROLLBACK</code> genuinely reverts traffic
to zero while keeping the canary version visible as a fact, not erasing it; a <code>HOLD</code>
genuinely changes nothing about the traffic split. The desired-state file is treated as the actual
source of truth this whole build is organized around — the way Session 8.3 argued Git must be —
not as an output log a human might or might not bother reading.
</div>

<p>
The distinction that matters isn't more fields, or more thresholds — it's whether a canary's small
sample gets treated with the same suspicion in both directions (looking good and looking bad
alike), and whether the file this tool writes actually reflects the full consequence of its own
decision, not just the one number (traffic percentage) that's easiest to update. That's the same
lesson Session 7.6 taught for a Terraform module's call sites, now one layer up the stack: a
build that runs without error and a build that actually embodies the week's judgment calls are not
the same claim, and only one of them is actually done.
</p>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Checking thresholds before sample size (or not checking sample size at all) produces confident, wrong decisions on small samples — in either direction.</li>
<li>A "done technically" <code>PROMOTE</code> updates the traffic number; a "done well" one updates the whole story the file tells.</li>
<li>The desired-state file is the actual source of truth this build is organized around, not an afterthought output.</li>
</ul>
</div>

---

## Part 4: Reflection — What Clicked, What's Still Fuzzy

Before Week 8's written exam, take five honest minutes to answer these for yourself:

- Could you explain, without looking back at any chapter, why a canary's sample size has to be
  checked *before* its error rate or eval score — not "it depends," but the actual reason a small
  sample that looks healthy is just as untrustworthy as one that looks unhealthy? If that's fuzzy,
  Session 8.5 is worth a second pass.
- When you filled in `build_next_desired_state`'s `PROMOTE` branch, did it occur to you
  immediately that `stable_version` and `canary_version` both needed to change, or did you first
  write a version that only touched `canary_traffic_pct` and had to come back to it?
- If someone handed you this exact controller and its two input files right now and asked "would
  you trust this to auto-commit its decision with no human review," could you give a real answer —
  naming which of the four actions (`ADVANCE`, `HOLD`, `ROLLBACK`, `PROMOTE`) you'd actually want
  fully automated versus which should require a person to look first?

This isn't busywork. Week 9 builds directly on top of the assumption that a deployment's promotion
path is now something you declare, gate, and reconcile automatically — because Cloud & AI Platform
Engineering raises the next layer of this same question: once a team can reliably ship one service
this way, what does the platform underneath it actually need to look like to support many teams
doing this at once, safely, without every team reinventing this exact controller from scratch.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Shaky on sample-size-before-trusting-a-signal &rarr; Session 8.5. Shaky on declared-vs-observed reconciliation generally &rarr; Session 8.3.</li>
<li>Being able to say which of ADVANCE/HOLD/ROLLBACK/PROMOTE you'd trust fully automated, and which you wouldn't, is the specific skill this build builds.</li>
<li>Honest self-assessment now is cheaper than discovering a gap later.</li>
</ul>
</div>

---

## Points to Remember

- **A canary's metrics are only as trustworthy as its sample size, checked first, every time.**
  `evaluate_health_signal` refuses to look at `error_rate` or `eval_score` at all until
  `sample_size` clears the minimum — a small sample can't prove health any more than it can prove
  a regression, in either direction.
- **`PROMOTE` is a distinct, more consequential action than `ADVANCE`, not "advance to 100%."**
  Reaching the ramp's final step healthily means the canary *becomes* the new stable version —
  `stable_version` and `canary_version` both have to change, or the resulting desired-state file
  is internally contradictory.
- **The desired-state file is the actual source of truth, not an output log.** This build's
  controller writes an updated `desired_state.json`-shaped file specifically because that's what a
  real reconciliation decision produces in a real GitOps setup — a printed verdict nobody commits
  anywhere hasn't actually reconciled anything.
- **A `ROLLBACK` doesn't erase the canary — it stops routing traffic to it.** Clearing
  `canary_traffic_pct` to zero while leaving `canary_version` visible in the file keeps the
  rollback itself a fact in Git history, not something silently swept away.
- **This build reuses every earlier session's rules as one connected system, not five separate
  facts.** A release gate's ALLOW/BLOCK/NEEDS_APPROVAL shape explains this controller's decision
  structure (8.1); canary as a deployment strategy explains what's actually being rolled out (8.2);
  declared-vs-observed reconciliation explains the two input files' relationship (8.3); ArgoCD/
  Flux's real reconciliation loop explains what this tool is simulating (8.4); and sample-size-
  before-trusting-a-signal explains the one check that gates everything else (8.5).

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-08/session-8.6-quiz.md`](../../assessments/quizzes/week-08/session-8.6-quiz.md) · Answer key: [`assessments/answer-keys/week-08/session-8.6-quiz-answers.md`](../../assessments/answer-keys/week-08/session-8.6-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk me through how you'd design a minimal GitOps-managed canary rollout for a service with
   two versions — what does the desired state actually need to declare, what does the observed
   signal need to report, and what decides when the canary advances, holds, rolls back, or gets
   promoted?"*
2. *"A canary at 5% traffic has served 40 requests and every one of them succeeded. A teammate
   wants to advance it to 25% immediately, since the metrics 'look great.' What's your actual
   objection, if you have one?"*
3. *"Your canary rollout controller prints 'PROMOTE — canary is now serving 100% of traffic' but
   never actually writes that decision anywhere Git would see it. What's wrong with that, in a real
   GitOps setup?"*
4. *"Design the four possible outcomes of reconciling a canary's observed metrics against its
   declared ramp — what are they, and what's the actual difference between 'advance to 100%' and
   'promote'?"*
5. *"If you had to pick exactly one of ADVANCE, HOLD, ROLLBACK, or PROMOTE to require human
   approval before it's ever auto-committed to a real GitOps repo, which would you pick, and why
   not the others?"*

The full Week 8 written exam, covering all six sessions, is in [`assessments/written-exams/week-08-exam.md`](../../assessments/written-exams/week-08-exam.md).

---

## Core path — guided activity

Build the full `gitops_canary_controller.py` described in Part 1 — implement `evaluate_health_signal`,
`decide_reconciliation_action`, and `build_next_desired_state` — then run it against all four
provided scenario file pairs (`desired_state.json` + `observed_metrics.json` for `ADVANCE`,
`desired_state.json` + `observed_metrics_low_sample.json` for `HOLD`, `desired_state.json` +
`observed_metrics_regression.json` for `ROLLBACK`, and `desired_state_at_25pct.json` +
`observed_metrics_healthy_25pct.json` for `PROMOTE`), and confirm your output and each run's
`desired_state.next.json` match the reference solution. Full starter structure:
[`codebase/exercises/week-08/session-8.6/`](../../codebase/exercises/week-08/session-8.6/).

## Pro path — extended challenge

Extend `gitops_canary_controller.py` with one additional, genuinely useful check of your own
design — for instance, a `latency_p99_ms` threshold alongside `error_rate` and `eval_score`, or a
rule that refuses to advance more than once within some minimum observation window even when the
metrics look healthy. Then write a short paragraph, from a platform-team lead's seat, on which of
this controller's four actions you'd trust to run fully automated in a real GitOps pipeline versus
which should only ever produce a recommendation a human reviews before merging — the same
required-vs-advisory line Sessions 1.6 through 7.6 have each raised, now applied to a live rollout
decision.

## What's next

**Week 8's written exam** covers all six sessions — CD vs. CI, deployment strategies, GitOps
principles, ArgoCD/Flux in practice, progressive delivery for models, and this session's synthesis
build. Week 9 picks up with Cloud & AI Platform Engineering — cloud architecture fundamentals,
landing zones, platform engineering, and the building blocks of an AI platform — building directly
on the assumption that a deployment's promotion path is now something you declare, gate, and
reconcile as code, not something applied by hand and trusted to keep working.
