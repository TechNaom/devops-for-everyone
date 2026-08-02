# Session 10.1: The Three Pillars

**Week:** 10 — Observability & SRE for AI Systems
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Every week so far has built something that can fail in production: a CI pipeline (Week 3), a container (Week 4), a Kubernetes deployment (Weeks 5–6), infrastructure defined as code (Week 7), a release delivered through CD and GitOps (Week 8), a service running on cloud and AI platforms (Week 9). None of that matters if, when something breaks, you can't figure out what and why — fast, and with confidence. "Observability" is the umbrella term for that capability, and like "CI/CD," people say **metrics, logs, and traces** together so often that the boundaries blur into one vague idea: "the monitoring stuff." That blur is expensive the moment you're actually paged. This chapter draws the line precisely — what each of the three pillars is actually *for*, the specific question each one answers that the other two structurally cannot — because every remaining session in Week 10 (instrumenting a service, SLOs, AI-specific observability, incident response) assumes you already have this vocabulary exactly right.

---

## Part 1: Metrics — the Shape of the System, Cheaply

### What a metric actually is

A **metric** is a numeric measurement, aggregated over time: request count, error rate, CPU usage, p50/p95/p99 latency. Metrics don't record individual events — they record a rolling summary. "847 requests in the last minute, 12 of them errored, p99 latency was 340ms" is a metric. Nobody's specific request is in there; it's already been folded into a number.

That aggregation is metrics' entire value proposition. Because a metric is a small, fixed-size number (or a small set of numbers) updated continuously, rather than a growing pile of individual records, it is **cheap to store and cheap to query at very high volume** — a service handling ten million requests a day produces the same handful of metric time-series it would if it handled ten thousand. That's exactly what makes metrics good for two things nothing else in observability does as well: **dashboards** (a handful of numbers, cheap to redraw every few seconds, showing the shape of the whole system at a glance) and **alerting** (a rule like "page someone if error rate exceeds 5% for five minutes" is cheap to evaluate continuously, because it's comparing one number against a threshold, not scanning anything).

<div class="what-is">
<span class="label">What is... "the shape of system behavior," precisely?</span>
"Shape" here means the aggregate pattern a metric reveals over time — not any one event, but the trend: request volume climbing, error rate spiking, latency percentiles drifting upward. A single request succeeding or failing tells you almost nothing on its own; a metric answers "is the system, as a whole, behaving normally right now, and how has that changed" — which is precisely the question you need answered first, before you know whether to look any closer at all.
</div>

### The same aggregation is the limitation

Metrics answer **"what is the overall shape of system behavior right now, and how has it changed"** — cheaply, at scale, continuously. But the moment a value is folded into an aggregate, the individual detail behind it is gone. A metric can tell you error rate spiked from 0.2% to 6% at 14:32 — it cannot tell you *which specific request* failed, what that request's payload was, what error message it produced, or why. That detail was never stored in the metric to begin with; it was averaged, counted, or percentile-bucketed away the instant it was recorded. This isn't a tooling limitation someone could fix with a better metrics system — it's structural. The entire reason a metric is cheap at high volume is that it throws away per-event detail; you cannot have both the cost profile of a metric and the per-request detail of something else without changing what a metric fundamentally is.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A metric is a numeric measurement aggregated over time — request count, error rate, latency percentiles — never an individual event.</li>
<li>Metrics answer "what is the overall shape of system behavior right now, and how has it changed" — and their pre-aggregation is exactly what makes them cheap enough for continuous dashboards and cheap alerting at high volume.</li>
<li>That same aggregation is the limitation: a metric can tell you error rate spiked, but the specific failing request's detail is already gone the moment it was folded into the number — structurally, not just as a tooling gap.</li>
</ul>
</div>

---

## Part 2: Logs — the Detail of One Specific Event

### What a log actually is

A **log** is a discrete, timestamped record of one specific event: a line saying exactly what happened, often with rich context attached — a specific error message, a full stack trace, a specific user ID, a specific request's full detail. Where a metric is a number that already forgot which request contributed to it, a log is the opposite: full detail about exactly one thing that happened, at exactly one moment, with nothing averaged away.

Logs answer **"what exactly happened, for this one specific event?"** — the detailed question a metric structurally cannot answer, because the metric already discarded that detail on the way to being cheap. When the on-call engineer needs to know the *exact* exception message, the *exact* request payload that triggered a failure, or the *exact* sequence of steps one specific request went through inside one service, logs are the only one of the three pillars built to hold that.

### The trade-off runs the opposite direction from metrics

Logs' richness is exactly what makes them expensive at volume — storing and indexing a full, searchable record of every request (not a rolling summary of all of them) scales with traffic in a way a metric's fixed-size aggregate never has to. And unlike a metric's dashboard, which is cheap to scan for "does anything look wrong," logs generally aren't something you browse to *discover* a problem — searching every log line for every service, with no starting point, is either too slow to be useful or too expensive to run routinely. Logs are at their best when you already have a hypothesis about *where* to look — which time range, which service, roughly what to search for — usually because a metric's alert already pointed you there first.

<div class="real-world">
<span class="label">A log without a starting point is a needle search</span>
A team notices "some requests are failing" but has no alert, no time range, and no service narrowed down — just "logs" as an undifferentiated pile across forty services. Grepping all of it for "error" returns thousands of irrelevant lines from services having a perfectly normal day, because errors happen at some baseline rate everywhere. The search only becomes tractable once something — almost always a metric — narrows it to "this service, this five-minute window." Logs answer the *what exactly happened* question extremely well, but only once something else has already answered *where* and *when* to look.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A log is a discrete, timestamped record of one specific event, with rich context a metric never retains — the exact error, the exact request, the exact stack trace.</li>
<li>Logs answer "what exactly happened, for this one specific event" — the opposite trade-off from metrics: more detail, but far more expensive to store and search at volume.</li>
<li>Logs are most useful once you already have a hypothesis about where to look — usually because a metric's alert already narrowed the search first.</li>
</ul>
</div>

---

## Part 3: Traces — the Journey Across Services

### The question neither metrics nor logs can answer alone

A **trace** is the connective tissue metrics and logs don't provide on their own: a single request's full journey across multiple services, showing exactly how long each hop took and where, in a multi-service call chain, time was actually spent. A trace is built from **spans** — one span per service (or per unit of work) the request touched — linked into a tree by parent-child relationships, so the whole journey can be reconstructed and inspected as one connected picture, not scattered pieces.

Traces answer **"for this one specific slow (or failed) request, which of the services it touched was actually the bottleneck?"** — and this is a question a metric and a log both structurally cannot answer alone, for different reasons. A metric only sees its own service in isolation — an individual service's latency dashboard has no visibility into what a request was doing in six other services before or after it arrived. A log shows one service's event in detail — but not the cross-service chain that event was part of; a log line from `search-service` doesn't know that `search-service` was itself waiting on `elastic-cluster`, which was waiting on `shard-lookup`. Only a trace connects those individually-true, individually-incomplete pictures into one request's actual journey.

<div class="what-is">
<span class="label">What is... a span, precisely?</span>
A span is one unit of work inside a trace — typically one service's handling of one request, though a single service can also emit multiple nested spans for sub-operations within itself. Every span records what it was (a service or operation name), when it started, how long it took, and (except for the root span) which span it's a child of. A parent span's duration always includes its children's time nested inside it, because the parent was "in progress," waiting on the downstream call, for the entire time its children were running underneath it — which is exactly why a naive "which span has the longest duration" question gives a misleading answer: it almost always points at a span near the root, not the actual bottleneck. This session's exercise builds exactly this calculation.
</div>

### Why this stops being optional once systems aren't monoliths

This pillar earns its place specifically because of what Weeks 4–6 built: systems made of many services calling each other, not one monolith. In a monolith, "the request was slow" and "which part of the code was slow" are close to the same question, answerable from that one process's own logs and metrics. Once a request crosses seven, ten, or twelve services — each with its own logs, its own metrics, its own dashboard — "the request was slow" stops being a question any single service's own signals can answer. Nothing about *any one* service's metrics or logs tells you it was specifically the third hop in the chain that ate 90% of the time; that's a cross-service question, and a trace is the only one of the three pillars built to answer it.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A trace reconstructs one request's full journey across multiple services from linked spans, showing exactly how long each hop took.</li>
<li>Traces answer "which of the services this request touched was actually the bottleneck" — a question a metric (sees only its own service) and a log (shows one event, not the cross-service chain) both structurally cannot answer alone.</li>
<li>This matters specifically once a system is many services calling each other, not one monolith — "the request was slow" stops being answerable from any single service's own signals.</li>
</ul>
</div>

---

## Part 4: Why You Need All Three Together (and Why This Matters More for AI)

### The debugging flow each pillar narrows

A typical incident moves through the three pillars in order, and each one narrows the search the previous one couldn't: **metrics** fire an alert ("p99 latency spiked") — that's the "something is wrong, right now" signal, cheap enough to run continuously. **Traces** then answer which of the (possibly many) services in the request's chain is actually slow — narrowing "something's wrong somewhere" down to "it's specifically this one service." **Logs** from that specific service then answer exactly what that service was doing, for one specific request, in full detail — narrowing "this service is slow" down to the exact cause.

Skipping any one pillar costs something specific, not just "less visibility" in the abstract: skip metrics and you're flying blind — nothing tells you something is wrong until a person notices manually or a customer complains. Skip traces in a multi-service system and you know something's wrong but have to guess which service, checking each one's own dashboard by hand. Skip logs and you know which service is slow but not the specific cause — you're staring at a dashboard that says "this service" with no way to see the actual error, the actual payload, the actual stack trace behind it.

<div class="real-world">
<span class="label">40 minutes blind vs. under 2 minutes with a trace</span>
An on-call engineer gets paged: p99 latency is up across the board. The system has 12 microservices in the request's call chain, and there's no tracing set up yet — only metrics. The dashboard confirms latency is elevated, but that's all it can say; each service's own latency metric looks locally unremarkable on its own dashboard, because the actual delay is happening in how long one service waits on another, not in any one service's isolated processing time. With no trace to point at a specific hop, the engineer has to open each of the 12 services' own dashboards and logs one at a time, checking each in turn for anything unusual — a slow, manual, service-by-service search that burns roughly 40 minutes before the actual downstream culprit turns up.<br><br>
Now replay the same incident with tracing in place. A single trace for one of the slow requests shows, immediately and visually, that 90% of the request's total time was spent in one specific downstream call — the exact service, the exact hop, right there in the span breakdown, exactly the way this session's exercise computes self-time to find it programmatically. The same incident goes from a 40-minute blind, service-by-service investigation to under 2 minutes: metrics said something was wrong, the trace said exactly where, and the engineer can go straight to that one service's logs for the specific cause instead of guessing across all twelve.
</div>

### Why traditional metrics aren't sufficient for AI systems specifically

Everything above holds for any multi-service system, but AI-serving systems add a wrinkle traditional infrastructure metrics were never built to catch. For a typical CRUD service, "200 OK, normal latency" is a reasonably strong proxy for "this worked correctly" — a request that returns successfully and quickly usually *did* what it was supposed to do. For an LLM-backed system, that proxy breaks: a call can return **200 OK, completely normal latency, and still have served a badly wrong, unsafe, or fabricated answer**. Nothing about the HTTP status code or the latency number reflects the actual *content* of what got served — a hallucinated fact, an unsafe recommendation, a response that ignored the user's actual question, all look identical to a perfectly correct response from the outside of a metrics dashboard.

That gap is exactly why traditional infrastructure metrics — latency, error rate, throughput — are **necessary but not sufficient** for AI systems in a way they roughly are for most ordinary services. It's not that metrics, logs, and traces stop mattering for AI systems; every argument in this chapter still holds. It's that they stop being *enough on their own*, which is precisely why Session 10.4 adds AI-specific observability signals — token cost, output quality scoring, hallucination monitoring — **on top of** these three foundational pillars, not instead of them. You still need to know a service is up, still need to know which hop in a chain is slow, still need the exact log line for a specific failure — those questions don't go away. AI systems just add a fourth category of question ("was the *content* of this successful-looking response actually correct and safe") that none of the three foundational pillars, even used perfectly together, were ever designed to answer.

<details>
<summary>Go Deeper: if metrics/logs/traces can't catch a bad AI answer, why learn them first?</summary>
<p>
Because the AI-specific signals Session 10.4 introduces don't replace the need to know your service is up, know which of twelve services in a chain is the bottleneck, or have the exact log line for a specific failure — an LLM-serving system is still a distributed system underneath, subject to every ordinary failure mode a non-AI service has (a downstream call timing out, a pod getting OOM-killed, a database connection pool exhausting). Token cost and hallucination monitoring answer a genuinely new question, but they don't answer "why is this pod crash-looping" or "which of these six services is actually slow" — those are still metrics-and-traces questions, unchanged by the fact that one of the services happens to be calling a model. Getting this vocabulary precise now is what lets Session 10.4 cleanly say "add this on top," instead of re-explaining what a metric is.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A typical incident flow is metrics (something's wrong) → traces (which service) → logs (exact cause) — each pillar narrows what the previous one found; skipping one means flying blind or guessing.</li>
<li>For AI systems, a "successful" 200-OK, normal-latency LLM call can still have served a badly wrong or unsafe answer — meaning traditional metrics are necessary but not sufficient the way they roughly are for typical CRUD services.</li>
<li>Session 10.4's AI-specific signals (token cost, output quality, hallucination monitoring) sit on top of the three foundational pillars, not instead of them — every ordinary distributed-systems failure mode still needs metrics, logs, and traces to diagnose.</li>
</ul>
</div>

---

## Points to Remember

- **Metrics answer "what is the overall shape of system behavior, and how has it changed"** — cheap at high volume because they're pre-aggregated, which is exactly what makes them good for dashboards and alerting, and exactly why they can't tell you which specific request failed or why.
- **Logs answer "what exactly happened, for this one specific event"** — rich per-event detail, but expensive at volume, and generally useful only once you already have a hypothesis about where to look.
- **Traces answer "for this one slow or failed request, which service in the chain was actually the bottleneck"** — a question neither metrics (sees only its own service) nor logs (shows one event, not the cross-service chain) can answer alone.
- **A parent span's duration includes all its children's time nested inside it** — the real bottleneck is the span with the highest *self time* (its own duration minus its direct children's duration), not necessarily the deepest span or the one with the longest raw duration.
- **The typical debugging flow is metrics → traces → logs, each pillar narrowing the previous one's answer** — skipping metrics means flying blind, skipping traces in a multi-service system means guessing which service, skipping logs means knowing which service but not the exact cause.
- **"The request was slow" stops being answerable from one service's own signals once a system is many services calling each other, not one monolith** — exactly the world Weeks 4–6 built.
- **Traditional infra metrics are necessary but not sufficient for AI systems**: a 200-OK, normal-latency LLM call can still have served a wrong or unsafe answer, which is why Session 10.4 adds AI-specific signals on top of these three pillars, not instead of them.

---

## Quick Check: Fill in the Blanks

1. Metrics are numeric measurements __________ over time, which is exactly what makes them cheap to store and query at high volume.
2. A metric can tell you error rate spiked, but it cannot tell you which specific __________ failed or why — that detail is gone the moment it's aggregated.
3. Logs are discrete, timestamped records of one specific __________, often with rich context a metric never retains.
4. A trace is built from linked __________ — one per service or unit of work a request touched — forming a tree that reconstructs the request's full journey.
5. The real bottleneck in a trace is the span with the highest __________ time, not necessarily the deepest span or the one with the longest raw duration.
6. A typical incident flow moves from metrics, to __________, to logs — each pillar narrowing what the previous one found.
7. Traditional infra metrics are necessary but not __________ for AI systems, because a successful-looking response can still be wrong or unsafe.

**Answers:** 1. aggregated — 2. request — 3. event — 4. spans — 5. self — 6. traces — 7. sufficient

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-10/session-10.1-quiz.md`](../../assessments/quizzes/week-10/session-10.1-quiz.md) · Answer key: [`assessments/answer-keys/week-10/session-10.1-quiz-answers.md`](../../assessments/answer-keys/week-10/session-10.1-quiz-answers.md)

Interview-style questions for this topic:

1. *"What specific question does each of metrics, logs, and traces answer that the other two structurally cannot?"*
2. *"Why are metrics cheap enough to alert on continuously, and why is that same property exactly what limits what they can tell you?"*
3. *"Explain why a trace becomes necessary once a system is many services calling each other rather than one monolith."*
4. *"Walk through a typical incident debugging flow across all three pillars — what does each one narrow down, and what happens if you skip one?"*
5. *"Why are traditional infrastructure metrics necessary but not sufficient for an LLM-serving system, in a way they roughly are for a typical CRUD service?"*

---

## Core path — guided activity

**Build a trace bottleneck finder.** You'll write a small Python script that takes `trace.json` — one request's spans across multiple services, forming a call tree — reconstructs that tree, computes each span's *self time* (its own duration minus time spent waiting on its children), and identifies which service actually consumed the most time: the real bottleneck, which is not necessarily the deepest span or the one with the longest raw duration in the list. Full instructions: [`codebase/exercises/week-10/session-10.1/`](../../codebase/exercises/week-10/session-10.1/).

## Pro path — extended challenge

You'll design an **observability rollout priority order** for a company that currently has only metrics — no tracing, no structured logging — and recently spent 3 hours manually checking 8 services' dashboards one by one during an outage. You'll decide which pillar to add first, for which services, and justify the sequencing. Full instructions: [`chapters/session-10-1-the-three-pillars/project/index.html`](../../chapters/session-10-1-the-three-pillars/project/index.html).

## What's next

Session 10.2 — **Instrumenting a Service** — takes this session's vocabulary and makes it concrete: actually adding metrics, structured logs, and trace spans to a real service, so the next time an alert fires, the tooling to answer "which service, what exactly happened" is already in place instead of being built during the incident.
