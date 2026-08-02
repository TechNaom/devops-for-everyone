# Session 10.4: Observability for AI Systems

**Week:** 10 — Observability & SRE for AI Systems
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Session 10.1 made the case that the three pillars and the four golden signals — latency, traffic, errors, saturation — are necessary but not sufficient for an AI-serving system, without spelling out exactly what's missing. This chapter is that payoff: the specific, additional signals an AI system needs that a traditional dashboard doesn't collect at all. None of these are exotic — they're direct extensions of ideas this course has already built. Token-cost tracking is Session 9.5's LLM gateway argument (attribute spend, don't infer it from a bill) turned into an observability signal. Per-model latency percentiles are Session 10.1's "aggregation hides the specific problem" point, applied to the multi-model routing Session 9.5 introduced. Drift monitoring is Session 9.4's training/serving skew concept, made continuous instead of a one-time check. And hallucination/quality monitoring is Session 8.5's canary eval-gate machinery, run continuously in production instead of only during a rollout. The throughline across all four: a model can be answering every request with a normal-looking 200 status and normal latency while something real and expensive is quietly going wrong, and none of it shows up unless you're specifically watching for it.

---

## Part 1: Token-Cost Tracking as a First-Class Signal

### Cost isn't fixed per request the way it usually is

For a typical API call, cost is roughly fixed regardless of what's in the request — a lookup costs about the same whether the query is short or long. An LLM call breaks that assumption completely: cost varies directly with token count, on both sides of the exchange — the input tokens (the prompt, plus, critically, anything else stuffed into context: conversation history, retrieved documents, system instructions) and the output tokens (the generated response). Two requests that look identical at the infrastructure level — same endpoint, same 200 status, same rough latency — can cost wildly different amounts depending purely on how much text moved through the model.

That has a direct consequence for observability: cost has to be tracked **per request**, not inferred later from a monthly bill. A monthly bill tells you what happened in aggregate, four weeks after the fact, with no way to attribute it to a specific cause. Per-request token tracking — logged alongside the request the same way latency and status code already are — is the only way to catch a cost problem while it's still small enough to matter, and the only way to attribute it to a specific team or feature, tying directly back to Session 9.5's point that a gateway sees every request and can report cost by team as a natural byproduct of normal operation.

<div class="what-is">
<span class="label">What is... a cost spike as an observability signal, precisely?</span>
A cost spike is a sudden, sustained increase in tokens-per-request (or cost-per-request) relative to a known baseline — the same shape as any other anomaly a monitoring system watches for, just measured in tokens instead of milliseconds or error count. Treating it this way means it gets the same infrastructure every other signal gets: a dashboard, a baseline, a threshold, and an alert that pages someone — instead of being something nobody notices until finance asks why the bill tripled.
</div>

### Why every traditional golden signal can look completely normal

This is the sharpest version of the point: a bug that inflates token count doesn't touch error rate, doesn't touch latency in any way that trips an alert, and doesn't touch traffic at all. A prompt-template bug that accidentally re-sends the full conversation history on every turn instead of just the new message triples input token count — but the request still succeeds, still returns a normal-shaped response, still completes in roughly the same time. Every golden signal from Session 10.1 reports green. The only thing that moved is a number no traditional dashboard was ever built to watch.

<div class="real-world">
<span class="label">Worked scenario: the bug the dashboard couldn't see</span>
A customer-support LLM feature ships a prompt-template change. A bug in the change causes the full conversation history to be re-sent on every turn instead of just the newest message — a subtle mistake, easy to make, easy to miss in review. For two full weeks, every traditional signal looks completely healthy: latency is normal, the error rate sits at 0%, traffic is exactly what's expected for the time of year. Nobody notices anything, because nothing that anyone is watching actually changed. Token cost per request, meanwhile, has quietly tripled the entire time — invisible, because nobody is tracking it as a live, alertable metric; it only shows up in the aggregate at the end of the billing cycle. The bug is discovered only when the monthly invoice arrives and someone asks why it's three times higher than last month. Only then does the team add cost-per-request as a tracked, alertable signal — and the honest retrospective conclusion is that it should have paged someone on day one, the same day the prompt template shipped, not fourteen days and one invoice later.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Unlike a typical API call, an LLM call's cost varies directly with input AND output token count — which means cost has to be tracked per request, not inferred later from a bill.</li>
<li>Per-request tracking is also what makes per-team/per-feature cost attribution possible, tying directly back to Session 9.5's gateway argument.</li>
<li>A token-cost spike is a real production incident that is completely invisible to every traditional golden signal — latency, error rate, and traffic can all look perfectly normal while cost per request silently multiplies.</li>
</ul>
</div>

---

## Part 2: Latency Percentiles Per Model, Not Per Service

### One aggregate number hides which model is actually slow

Session 9.5's gateway routes requests across multiple models — a small, fast model for simple requests, a large frontier model for anything that needs deeper reasoning. Those models have fundamentally different latency profiles: a small model might respond in a couple hundred milliseconds; a large frontier model can take ten times as long for a comparably-sized request. That's not a bug in either model — it's the expected cost of more capability.

The problem is what happens when a dashboard reports one aggregate p99 latency number, blended across every model the gateway routes to. That single number is close to meaningless for diagnosing anything, for the same reason Session 10.1 warned that aggregation hides the specific problem: it tells you *something* about typical latency across all traffic, but it can't tell you *which* model is actually the one that's slow, and — worse — it can mask a genuine regression in one specific model behind an average that still looks acceptable, especially if that model isn't the majority of total traffic.

<div class="output-block">
<span class="output-label">Why the blended number lies</span>
<pre><code>Blended p99 across all models today:      620ms   (looks fine, barely moved)

Per-model breakdown:
  fast-model      (85% of traffic)  p99 = 320ms   (normal)
  frontier-model  (15% of traffic)  p99 = 4400ms  (2.4x its own baseline -- a REAL regression)

The blended number stayed near-normal because the majority-traffic model
carried it. The one model that's actually broken is invisible unless
latency is tracked and alerted on PER MODEL, not just per service.</code></pre>
</div>

### The fix: latency percentiles segmented by model

The observability fix is straightforward to state and easy to skip in practice: track p50/p95/p99 latency segmented by model, with its own baseline and its own alert threshold per model — not one blended number for the whole gateway. A regression in the frontier model needs to be comparable against the frontier model's own historical latency, not against a number that's mostly describing a different, unrelated model's behavior. This is exactly the kind of per-dimension breakdown that turns a single misleading aggregate into a signal someone can actually act on.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A service that routes across multiple models has fundamentally different latency profiles per model — a small fast model and a large frontier model can differ by 10x, which is expected, not a bug.</li>
<li>A single blended p99 across all models hides which specific model is actually slow, and can mask a real regression behind an average that still looks fine — Session 10.1's "aggregation hides the specific problem," applied to multi-model serving.</li>
<li>The fix is tracking latency percentiles segmented by model, each with its own baseline and alert threshold, not one number for the whole gateway.</li>
</ul>
</div>

---

## Part 3: Drift Monitoring in Production — Skew, Continuously

### The same concept as Session 9.4's skew, applied to live traffic over time

Session 9.4 introduced training/serving skew: a model quietly fed a different feature distribution in production than it was trained on, with no error anywhere — just degraded predictions. That was framed as something you check, largely once, when standing up a serving path. Production drift monitoring is the same underlying question — are the distributions the model sees still similar to what it was trained and evaluated on? — asked continuously, over time, against live traffic, because the answer can change even when nothing about the model or the serving code changes at all.

A model can be working exactly as designed — the code hasn't changed, the weights haven't changed, the serving infrastructure hasn't changed — and still get quietly worse in practice, purely because the world changed around it. New slang enters the language. A new product category launches and users start asking about it. A world event shifts what fraction of questions are about a given topic. None of that is a bug in the traditional sense. It's a distribution shift, and the model is still doing exactly what it was trained to do — it's just being asked a population of questions it was never particularly good at, in growing proportion.

<div class="what-is">
<span class="label">What is... input distribution drift, precisely?</span>
Input distribution drift is a change, over time, in the statistical shape of what a production model is actually being asked — the topics, vocabulary, length, or category mix of real incoming requests — relative to the distribution it was trained and evaluated against. It's measured the same way Session 9.4's skew detector measured feature drift: summary statistics (or, for text, proxies like topic-cluster proportions, embedding-distribution shifts, or out-of-vocabulary rate) computed on a live window and compared against a training-time or evaluation-time baseline.
</div>

### Why no traditional error-rate metric catches this

This is a genuinely distinct failure mode from a bug, and the distinction matters operationally: a bug produces an error, a stack trace, a non-200 status — something a traditional signal can catch. Drift produces none of that. The model isn't failing in any way a request-level error metric can see; it's returning a normal, well-formed, confident answer to every request, some growing fraction of which it's simply less equipped to answer well because the underlying world has moved. Catching this requires deliberately comparing today's input distribution against a stored baseline on an ongoing basis — it will never announce itself through an exception.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Production drift monitoring is Session 9.4's training/serving skew concept made continuous — comparing live input distributions against a training/eval baseline on an ongoing basis, not as a one-time check.</li>
<li>A model can be working exactly as designed and still get quietly worse purely because the world around it changed — new slang, a new product category, a shift in what users ask about.</li>
<li>This is a distinct failure mode from a bug: there's no error, no stack trace, no non-200 status — the model is answering confidently, just a population of questions it was never especially good at, in a growing share of traffic.</li>
</ul>
</div>

---

## Part 4: Hallucination and Quality Monitoring — Proxies and Their Failure Modes

### The hardest signal, because nothing throws

Hallucination and general answer-quality monitoring is the hardest and most AI-specific signal in this chapter, for one structural reason: there's no exception thrown and no non-200 status code when a model confidently states something false. Every mechanism the rest of observability relies on — an error bubbling up, a status code, a stack trace — depends on the system itself recognizing that something went wrong. A hallucinating model doesn't recognize anything; it produces a normal, well-formed, often highly confident response that happens to be wrong.

### Two approaches, used together

**Automated eval-scoring of a sample of live production outputs.** This runs the same kind of evaluation Session 8.5's canary eval gates use — an automated quality score computed against a benchmark or a judged rubric — except continuously, on a sample of real production traffic, rather than only at rollout time against a canary slice. The advantage is directness: it's actually measuring output quality, not something correlated with it. The cost is that scoring is itself expensive and imperfect (an automated judge has its own failure modes), so it typically runs on a sample, not every request, which trades completeness for cost.

**Proxy signals correlated with quality problems.** A spike in immediate user regeneration requests (the user asks the model to try again right after getting an answer), a spike in explicit thumbs-down feedback, a spike in follow-up messages like "that's wrong" — all of these correlate with quality problems without requiring an expensive eval pass on every request. They're cheap to compute because the system already has the underlying event (a regenerate click, a feedback button) for other reasons.

<div class="real-world">
<span class="label">Why proxies are imperfect, concretely</span>
Every proxy signal has a known failure mode where it can move for a reason that has nothing to do with quality. A UI redesign that makes the regenerate button harder to find will suppress the regeneration-rate signal even if answer quality is actually worse that week — users who would have clicked "regenerate" simply can't find the button, so the metric looks fine while the underlying problem is real and growing. A thumbs-down button that's confusingly labeled will undercount real dissatisfaction. A spike in "that's wrong" follow-up messages could just as easily mean a single confused user is repeating themselves in one long session, not that quality dropped broadly. None of these proxies is wrong to use — they're wrong to trust <em>alone</em>.
</div>

### Why a mature setup uses several signals together

Because every individual proxy has its own known failure mode, and none of them is directness itself, a mature observability setup doesn't lean on any single proxy in isolation. It tracks several — regeneration rate, thumbs-down rate, negative-follow-up rate, and periodic automated eval-sampling — and treats agreement across multiple signals as much stronger evidence than any one signal moving alone. This mirrors Session 8.5's rollback-trigger design directly: that session's canary rollback logic used both an eval-score threshold and a user-feedback delta together, precisely because a single signal, on a small sample, can't reliably distinguish a real regression from noise or an unrelated confound.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Hallucination/quality monitoring is the hardest AI-specific signal because nothing throws — a confidently wrong answer looks identical, at the infrastructure level, to a confidently correct one.</li>
<li>Two approaches: automated eval-scoring of a sample of live production outputs (Session 8.5's canary eval-gate machinery, run continuously instead of only at rollout), and cheaper proxy signals — regeneration-request spikes, thumbs-down spikes, negative-follow-up spikes.</li>
<li>Every proxy is imperfect and has a known failure mode (e.g., a UI bug that hides the regenerate button suppresses the regeneration-rate signal even if quality is genuinely bad) — a mature setup uses several signals together rather than trusting any single proxy alone.</li>
</ul>
</div>

---

## Points to Remember

- **An LLM call's cost varies directly with input and output token count**, unlike most API calls — which means cost has to be tracked per request, not inferred later from a monthly bill, and tied to Session 9.5's gateway for per-team attribution.
- **A token-cost spike can be a real incident that every traditional golden signal misses completely** — latency, error rate, and traffic can all look perfectly normal while cost per request silently multiplies.
- **A single blended latency number across a multi-model gateway hides which specific model is actually slow**, and can mask a real regression behind an average that still looks fine — track p50/p99 latency segmented by model, each with its own baseline.
- **Production drift monitoring is training/serving skew (Session 9.4) made continuous** — comparing live input distributions against a training/eval baseline on an ongoing basis, because the world can shift under a model that hasn't changed at all.
- **Drift is a distinct failure mode from a bug**: no error, no stack trace, no non-200 status — the model just answers a population of questions it was never especially good at, in a growing share of traffic.
- **Hallucination monitoring needs either continuous eval-sampling (Session 8.5's canary eval-gate machinery, run in production) or proxy signals** — regeneration-request spikes, thumbs-down spikes, negative-follow-up spikes.
- **Every quality proxy is imperfect and has a known failure mode** (a UI bug can suppress a signal even when quality is genuinely bad) — a mature setup uses several signals together, not any single proxy alone.

---

## Quick Check: Fill in the Blanks

1. Unlike most API calls, an LLM call's cost varies directly with __________ count, on both the input and output side.
2. A cost spike from a prompt-template bug can be invisible to every traditional __________ signal — latency, error rate, and traffic all look normal.
3. A single blended latency number across a multi-model gateway hides which specific __________ is actually slow.
4. Production drift monitoring is Session 9.4's training/serving __________ concept, applied continuously to live traffic instead of as a one-time check.
5. Drift is a distinct failure mode from a bug because there's no __________ or non-200 status — the model just answers a population of questions it was never especially good at.
6. Hallucination monitoring relies on either continuous __________-sampling of live outputs, or proxy signals like regeneration-request or thumbs-down spikes.
7. Every quality proxy signal is __________ and has a known failure mode, which is why a mature setup uses several signals together.

**Answers:** 1. token — 2. golden — 3. model — 4. skew — 5. error (or exception) — 6. eval — 7. imperfect

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-10/session-10.4-quiz.md`](../../assessments/quizzes/week-10/session-10.4-quiz.md) · Answer key: [`assessments/answer-keys/week-10/session-10.4-quiz-answers.md`](../../assessments/answer-keys/week-10/session-10.4-quiz-answers.md)

Interview-style questions for this topic:

1. *"Why does an LLM-serving system need to track cost per request, when most services never need request-level cost tracking at all?"*
2. *"Explain why a single aggregate latency number is misleading for a service that routes across multiple models, and what the fix looks like."*
3. *"How is production drift monitoring related to training/serving skew, and why can a model get worse in production without any code or model change at all?"*
4. *"Why is hallucination monitoring structurally harder than every other observability signal covered so far, and what are the two main approaches to it?"*
5. *"A teammate wants to use regeneration-rate alone as the single source of truth for answer quality. What's wrong with that plan, and what would you propose instead?"*

---

## Core path — guided activity

**Build an AI observability anomaly detector.** You'll write a small Python script that takes a 14-day time series of daily aggregates (`daily_metrics.json` — request count, error rate, overall latency, per-model latency percentiles, total/average tokens, and a proxy quality signal) and implements three functions that detect a token-cost anomaly, a per-model latency regression, and a quality-proxy anomaly — explicitly calling out the days where traditional golden signals looked completely normal despite a real problem. Full instructions: [`codebase/exercises/week-10/session-10.4/`](../../codebase/exercises/week-10/session-10.4/).

## Pro path — extended challenge

You'll design the complete **AI-specific observability dashboard and alerting policy** for a fictional customer-support LLM service — given a full incident history including the token-cost-tripling scenario and a drift/hallucination near-miss, decide which signals to track, what thresholds to set, and what pages someone at 2 AM versus what's a daily-review item — the policy that would have caught each incident on day one instead of weeks later. Full instructions: [`chapters/session-10-4-observability-for-ai-systems/project/index.html`](../../chapters/session-10-4-observability-for-ai-systems/project/index.html).

## What's next

Session 10.5 — **Incident Response & Chaos Engineering** — takes everything this week has built about detecting a problem (three pillars, instrumentation, SLOs, and now AI-specific signals) and asks the next question: once you know something's wrong, how do you actually run the incident, and how do you deliberately break things on purpose — a game day — to find out whether your on-call process actually works before a real incident forces you to find out live.
