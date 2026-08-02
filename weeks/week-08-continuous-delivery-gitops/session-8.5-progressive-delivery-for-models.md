# Session 8.5: Progressive Delivery for Models

**Week:** 8 — Continuous Delivery & GitOps
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Every session this week has been building toward this exact problem. Session 8.1 drew the line between CI's verdict and CD's release decision, and flagged that model delivery needs an evaluation gate CI structurally can't provide. Session 8.2 laid out deployment strategies — blue-green, canary, rolling — and flagged canary as the natural fit for a model rollout specifically, because it bounds the blast radius of a bad release to a small slice of traffic instead of everyone at once. Sessions 8.3 and 8.4 argued that desired state belongs in Git, not in whatever a human remembers clicking, so there's always an audit trail for what's actually supposed to be running. This chapter is where all three threads converge on the hardest version of the release problem this week has been circling: safely rolling out a new model or LLM version, where "safely" can't just mean "the process didn't crash." A model can return a perfectly formed 200 response, at normal latency, while quietly getting worse — and that gap between "technically working" and "actually still good" is exactly what progressive delivery for models has to close.

---

## Part 1: Shadow Testing — Real Traffic, Zero Risk, and What That Costs You

### Sending a copy of traffic without ever serving the answer

**Shadow testing** — also called dark launching or traffic mirroring — sends a *copy* of real production traffic to the new model version in parallel with whatever's currently serving. The new version processes the same requests real users are sending, generates real responses to them, and every one of those responses is thrown away as far as the user is concerned: nobody ever sees the shadow model's answer. The two models' outputs are compared offline — where they agree, where they diverge, whether the new version's answers look better or worse on the categories of query that actually show up in production, rather than only on whatever a held-out benchmark happened to cover.

<div class="what-is">
<span class="label">What is... traffic mirroring, mechanically?</span>
At the infrastructure level, shadow testing usually means the request router (or a proxy sitting in front of it) duplicates each incoming request — one copy goes to the currently-serving model and its response is what the user actually receives; a second copy goes to the shadow candidate, and its response is logged for offline comparison and never returned to the client. The user-facing path never even knows the shadow request happened; if the shadow model times out, errors, or returns garbage, nothing about the real response changes.
</div>

### Zero risk, but it can't measure what it never showed anyone

The appeal is obvious: shadow testing carries **zero risk to users**, because nobody ever sees the shadow model's response. That also defines its exact limitation. Shadow testing can only ever measure **output differences** on real traffic — did the new model's answer differ from the old one's, and does the difference look better or worse by whatever automated comparison you're running. It structurally cannot measure **real outcomes**, because there's no real user reaction to observe: did the user rate the answer higher, did they need a frustrated follow-up question, did they abandon the session, did they come back tomorrow. None of that exists for a response nobody ever saw. Shadow testing tells you "these two models answer differently, and here's how" — it cannot tell you "and here's what actually happened when a real person read that answer," because that event never occurred.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Shadow testing sends a copy of real production traffic to a candidate model in parallel, but never serves its response to the user — only compares outputs offline.</li>
<li>Zero risk to users, because nobody ever sees the shadow model's answer.</li>
<li>Its exact limitation follows directly from that: it can measure output differences on real traffic, but structurally cannot measure real user outcomes — reaction, follow-up behavior, churn — because the user never actually saw the response.</li>
</ul>
</div>

---

## Part 2: Canary Rollout with Evaluation Gates — Real Risk, Real Outcomes

### The mechanism from Session 8.2, adapted for model quality

Session 8.2 introduced canary rollout as a deployment strategy: route a small percentage of real traffic to the new version, watch it, and ramp up gradually — 5% -> 25% -> 100% — if it looks healthy. Applied to a model release, the mechanism is the same, but *what "looks healthy" means* has to expand. A generic canary gates its ramp-up on infrastructure health: latency, error rate, CPU. That's necessary for a model canary too, but not sufficient — it's entirely possible for a new model version to be infrastructurally perfect (normal latency, zero 5xx errors, healthy resource usage) while its actual answers are measurably worse than what it's replacing. Gating a model canary on infrastructure health alone would let exactly that regression sail through every check, because nothing in "the process didn't crash" was ever designed to notice output quality declining.

A model canary's ramp-up needs to be gated on **model quality metrics** computed on that canary slice's actual outputs, alongside the infrastructure checks:

- **An automated eval score**, computed on the canary slice's real responses — the same kind of scoring a shadow test runs, except now it's being computed on outputs real users actually received, not on a comparison nobody saw.
- **A user-facing signal**, like thumbs-down rate or regeneration-request rate, computed on that same canary slice and compared against the currently-serving baseline's own rate for the same signal.

Often both together: the eval score catches the kind of regression an automated grader is good at noticing, and the user-facing signal catches whatever real users react to that an automated grader might miss entirely.

### Canary vs. shadow testing, directly

This is the sharpest way to state the trade-off Part 1 set up: **canary has real risk** — some users genuinely do see the new model's answers, and if it's worse, those specific users had a worse experience — **but it measures real outcomes**, because those users' actual reactions are observable. **Shadow testing has zero risk, but it can't measure real outcomes**, because nobody's reaction to a response they never saw exists to measure. Neither technique is a strictly better version of the other; they trade risk for measurement in opposite directions. That's exactly why most serious ML platforms run **both, in sequence**: shadow testing first, to catch obvious regressions cheaply before any real user is exposed to anything, and only then a real canary, to validate against actual user behavior before full promotion — because shadow testing's all-clear is a necessary check, not a sufficient one.

<div class="real-world">
<span class="label">"Shadow Testing Looked Great" — The Straight-to-100% Canary</span>
A team fine-tuned a new version of their customer-support model, ran a two-day shadow test against real traffic, and saw essentially no meaningful output differences from the currently-serving version — same tone, same accuracy on the categories they spot-checked, no red flags anywhere in the comparison. Confident, they skipped a graduated canary ramp entirely and shipped the new version straight to 100% of production traffic in one step. Within a day, a support team flagged a spike in escalations from non-English-language conversations specifically — a query category that, as it turned out, had made up a small enough fraction of the shadow test's traffic sample that the new model's real regression on it never generated enough signal to show up in the comparison. Rolling back meant every user in that category had already had a bad interaction, not a canary-bounded slice of them. The mistake wasn't running shadow testing — it correctly caught nothing wrong with the traffic it happened to see. The mistake was treating a clean shadow test as a substitute for a gradual canary ramp, instead of as the first of two checks that each catch something the other structurally can't. A canary starting at 5% would have exposed the same regression on real users, but bounded to a small, quickly-detectable slice, with room to catch it and roll back before it reached everyone.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A model canary needs to gate its ramp-up on model quality metrics — an automated eval score and/or a user-facing signal like thumbs-down or regeneration rate — computed on the canary slice's actual outputs, not just infrastructure health.</li>
<li>Canary carries real risk (some users see the new model) but measures real outcomes; shadow testing carries zero risk but can't measure real outcomes — they trade risk for measurement in opposite directions.</li>
<li>Most serious ML platforms run both in sequence: shadow first to catch obvious regressions cheaply, then a real canary to validate against actual user behavior — because each catches a class of problem the other structurally cannot.</li>
</ul>
</div>

---

## Part 3: Automated Rollback Triggers — Why "5xx Spiked" Isn't Enough

### The trigger has to be a quality signal, not just a health signal

A generic canary's rollback trigger is usually something like "error rate crossed X%" or "p99 latency doubled" — infrastructure signals that a service is breaking in an obvious way. Progressive delivery for models needs those same triggers, but they're not sufficient on their own, for the exact reason Part 2 already established: a model can be "working" — 200 responses, normal latency, no exceptions anywhere in the stack — while quietly getting worse at the one thing that actually matters, the quality of its answers. A rollback trigger built only around infrastructure health will happily watch a regressed model serve confidently wrong answers to an increasing share of traffic, because nothing about that failure mode trips a latency or error-rate alarm.

Concrete triggers a model canary needs, beyond infrastructure health:

- **An eval-score threshold breach on the canary slice** — the same automated quality score from Part 2, now used as an active rollback trigger rather than just a promotion gate: if the canary slice's score drops below a defined floor, roll back automatically rather than waiting for a human to notice.
- **A spike in negative user-feedback signals on the canary slice specifically, compared to the baseline's own rate** — thumbs-down rate, immediate-regeneration-request rate, session-abandonment rate — measured as a *delta against baseline*, not an absolute number, because some baseline level of negative feedback is normal for any model and what matters is whether the canary is meaningfully worse than what it's replacing.

### Why the sample has to be big enough before the trigger fires

Both of those triggers share a trap that a pure infrastructure metric mostly doesn't: they need a **statistically meaningful sample size** before they can be trusted, in either direction. A 2% canary slice with only 40 requests can't reliably distinguish a real regression from noise — a handful of unlucky responses can push an eval score below threshold purely by chance, and a false-positive rollback triggered by 3 bad responses out of 12 has a real cost too: it burns confidence in the rollout process, wastes the time spent investigating a "regression" that wasn't real, and trains people to distrust the automated trigger the next time it fires for real. The correct response to an inadequate sample isn't to promote (ignoring a possible real signal) or to roll back (acting on noise) — it's to **hold**: stay at the current traffic percentage and wait for enough data to actually trust the reading, in either direction.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">rollback-trigger-logic.txt</span>
</div>
<pre><code>for each canary step (e.g. 25% traffic):

  if sample_size < minimum_trustworthy_sample:
      -> HOLD at current traffic %, wait for more data
      (do NOT promote on a good-looking small sample;
       do NOT roll back on a bad-looking small sample)

  elif eval_score < floor  OR  negative_feedback_delta > max_allowed:
      -> ROLLBACK immediately
      (sample is big enough to trust -- this is a real signal, act on it)

  else:
      -> PROMOTE to the next traffic percentage</code></pre>
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A model canary's rollback trigger can't be infrastructure health alone — a model can return normal 200s at normal latency while its answers quietly get worse.</li>
<li>Concrete triggers: an eval-score threshold breach on the canary slice, and a spike in negative user-feedback signals compared to baseline's own rate — measured as a delta, not an absolute number.</li>
<li>Both triggers need a statistically meaningful sample size before firing — a tiny sample can't distinguish a real regression from noise, and a false-positive rollback on noise has a real cost of its own. The correct response to an inadequate sample is to hold, not to promote or roll back.</li>
</ul>
</div>

---

## Part 4: Why This Converges Everything from the Week

### The ramp itself becomes declared state, not just the final version

Session 8.3 and 8.4 argued that GitOps's core value is declaring desired state in Git — a commit says what's *supposed* to be running, so there's always an audit trail answering "what changed, when, and who decided it" instead of trusting whatever a live system's current state happens to be. Progressive delivery for models extends exactly that idea one level deeper. The declared state for a model release isn't just "which model version is live" — it's "which model version, **at what traffic percentage**, right now." A canary's progress through 5% -> 25% -> 100% is itself a sequence of state changes, and expressing each step of that ramp as its own Git commit gives the ramp-up the same audit-trail benefit Session 8.3 argued for the final state: every advance from one traffic percentage to the next is an explicit, reviewable, timestamped decision, not a live dashboard toggle an operator clicked with no record of why they judged that moment safe to advance.

That's the concrete difference between a canary ramp that's genuinely GitOps-managed and one that technically uses Git for the model artifact but manages the traffic split some other way: if 25% -> 100% happened because someone clicked a button in a dashboard, reconstructing *why* that decision was made — what the eval score was, what the sample size was, who judged it adequate — depends on whoever made the click having also written it down somewhere else, if at all. If 25% -> 100% happened because a commit changed a traffic-percentage field and that commit's message or linked automation recorded the eval score and sample size that justified it, the "what's running and why" answer this whole week has been building toward is automatically part of the historical record, not something bolted on after the fact.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>GitOps's desired-state-in-Git idea applies to a model canary's traffic percentage itself, not just to which model version is live.</li>
<li>Expressing 5% -> 25% -> 100% as a sequence of Git commits gives the ramp-up the same audit-trail benefit Session 8.3 argued for the final state — every step is an explicit, reviewable, timestamped decision.</li>
<li>A dashboard toggle produces the same traffic shift mechanically, but none of the audit trail — reconstructing why a step was judged safe depends on someone having written it down separately, if at all.</li>
</ul>
</div>

---

## Points to Remember

- **Shadow testing sends a copy of real traffic to a candidate model but never serves its response to the user** — zero risk, but it can only measure output differences, never real user outcomes.
- **Canary rollout with evaluation gates routes real traffic to the new model, gated on model quality metrics (eval score, negative-feedback rate) alongside infrastructure health, not infrastructure health alone.**
- **Canary has real risk but measures real outcomes; shadow testing has zero risk but can't measure real outcomes** — most serious ML platforms run both in sequence, because each catches a class of problem the other structurally cannot.
- **A model rollback trigger can't be "5xx spiked" alone** — a model can return normal responses at normal latency while quietly getting worse, so the trigger needs an eval-score floor and a negative-feedback-delta threshold on the canary slice specifically.
- **Both triggers need a statistically meaningful sample size before they fire** — a tiny sample can't distinguish a real regression from noise, and a false-positive rollback on noise has a real cost too. The correct response to an inadequate sample is to hold, not act.
- **A model rollout that skips the canary ramp because "shadow testing looked great" is making a category error** — shadow testing and canary catch different classes of problems; a clean shadow test result is not evidence that a gradual ramp is unnecessary.
- **GitOps's desired-state-in-Git idea extends to the canary ramp itself** — traffic percentage, not just model version, belongs in the declared state, giving every step of the ramp-up the same audit trail Session 8.3 argued for the final state.

---

## Quick Check: Fill in the Blanks

1. Shadow testing sends a copy of real traffic to a candidate model but never __________ its response to the user.
2. Shadow testing's core limitation: it can measure output differences, but structurally cannot measure real user __________.
3. A model canary's rollback trigger can't be infrastructure health alone, because a model can be __________ while its actual answers quietly get worse.
4. A canary rollback trigger needs a statistically meaningful __________ before it fires, or a false-positive rollback on noise becomes a real cost.
5. Most serious ML platforms run shadow testing and a real canary __________, not as substitutes for each other.
6. GitOps extends to a model canary's __________, not just to which model version is declared live.

**Answers:** 1. serves — 2. outcomes — 3. working (or: technically healthy) — 4. sample size — 5. in sequence — 6. traffic percentage

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-08/session-8.5-quiz.md`](../../assessments/quizzes/week-08/session-8.5-quiz.md) · Answer key: [`assessments/answer-keys/week-08/session-8.5-quiz-answers.md`](../../assessments/answer-keys/week-08/session-8.5-quiz-answers.md)

Interview-style questions for this topic:

1. *"Explain shadow testing and canary rollout for a model release, and describe exactly what each one can and cannot measure."*
2. *"A teammate says 'we ran a clean shadow test, so we can skip the canary ramp and ship straight to 100%.' What's wrong with that reasoning?"*
3. *"Why can't a model canary's rollback trigger be the same infrastructure-health trigger a generic canary uses?"*
4. *"A canary step at 3% traffic has 25 requests and a bad-looking eval score. Should it roll back? Why or why not?"*
5. *"How does GitOps's desired-state-in-Git idea apply to a canary ramp-up itself, not just to the final model version that's live?"*

---

## Core path — guided activity

**Build a canary ramp-up decider.** You'll write a small Python script that takes a canary's per-step metrics (`canary_metrics.json` — traffic percentage, sample size, eval score, negative-feedback rate compared to baseline, plus thresholds) and decides, for each step, whether to `PROMOTE`, `HOLD` (not enough data yet), or `ROLLBACK` (a threshold breached on an adequate sample) — printing a full step-by-step report. Full instructions: [`codebase/exercises/week-08/session-8.5/`](../../codebase/exercises/week-08/session-8.5/).

## Pro path — extended challenge

You'll design a **complete progressive-delivery policy for rolling out a new customer-support LLM** — shadow-test duration, canary steps and their thresholds, rollback triggers, and minimum sample sizes — against several realistic scenarios, including a false-positive-prone tiny sample and a real but subtle regression hiding in a traffic subcategory. Full instructions: [`chapters/session-8-5-progressive-delivery-for-models/project/index.html`](../../chapters/session-8-5-progressive-delivery-for-models/project/index.html).

## What's next

Session 8.6 — **Week 8 Lab: Mini Build Day** — puts everything from this week's five sessions together into one hands-on build, from a CD release decision through a deployment strategy, a GitOps-declared desired state, and a progressive model rollout with its own gates.
