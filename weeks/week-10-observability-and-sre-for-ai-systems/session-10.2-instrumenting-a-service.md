# Session 10.2: Instrumenting a Service

**Week:** 10 — Observability & SRE for AI Systems
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Session 10.1 named the three pillars — metrics, logs, and traces — and the debugging flow they enable: metrics tell you *something* is wrong, traces tell you *where*, logs tell you *why*. That flow is a clean story on a slide. It falls apart the moment you actually try to run it against a real incident, because nothing about "add metrics, logs, and traces" tells you *which* fields to put in a log line, *which* four numbers actually deserve a dashboard, or *which* of the five things a request does deserves its own timer. Naming the three pillars is definitions. This chapter is the practice: the specific, concrete decisions that make Session 10.1's debugging flow actually work when a real request fails at 2 AM, instead of collapsing into a pile of unstructured text nobody can search.

---

## Part 1: Structured Logging vs. Unstructured Logging

### The line everyone writes first

Almost every service starts with a log line that looks like this:

```
print(f"User {user_id} failed login")
```

It's perfectly readable. A human scanning a terminal can understand it instantly. That's also its entire problem: it's readable *only* by a human, scanning, one line at a time. The moment you need to answer "how many login failures happened in the last hour, broken down by reason," this log line gives you nothing but a wall of free text and a regex you'll be debugging at the exact moment you can least afford to.

### The fix: a consistent set of fields, not free text

**Structured logging** means every log line is a machine-parseable record — in practice, almost always a JSON object — with a consistent set of named fields, instead of an arbitrary sentence assembled per call site:

```
{"event": "login_failed", "user_id": 48213, "timestamp": "2026-08-02T14:03:11Z", "reason": "bad_password"}
```

This costs you something real: a JSON object is slightly less pleasant to eyeball raw in a terminal than a plain sentence. What it buys back is enormous — every field is now independently queryable and aggregable. "How many login failures in the last hour, by reason" stops being a regex problem and becomes a filter-and-group-by, because `event`, `reason`, and `timestamp` are fields, not substrings you have to hope are formatted consistently across every call site that ever wrote a login-failure log line.

<div class="what-is">
<span class="label">What is... the one field that matters more than any other?</span>
Above every other field, a structured log line needs a <strong>request ID</strong> (sometimes called a trace ID) — a unique identifier generated once, at the moment a request enters the service, and threaded through <em>every</em> log line that request produces, no matter how many functions, sub-operations, or services it passes through. This is the concrete mechanism that makes Session 10.1's "move from metrics to traces to logs" debugging flow actually work operationally: a trace shows you which request was slow or failed, and the request ID is what lets you pivot from that one trace directly to the exact log lines that request produced — not "logs from around that time," but <em>that request's</em> logs, and nothing else's.
</div>

### The practical rule

Every log line a service emits should include a consistent baseline set of fields — request ID first, then a timestamp, an event name, and whatever else is relevant to that event — rather than ad-hoc free text invented fresh at each call site. This isn't a style preference. A logging library that makes the request ID automatic (attached once per request, inherited by every log call inside that request's handling) is worth adopting specifically because it removes the one mistake that quietly destroys correlation: a call site that forgets to pass the ID through.

<div class="real-world">
<span class="label">Beautiful dashboards, 45 minutes to find one request</span>
A team's service had genuinely excellent metrics — clean dashboards, accurate latency graphs, an error-rate panel that paged on-call the moment things went wrong. At 2:14 PM, the error-rate panel spiked. The team knew <em>something</em> broke, and knew <em>when</em>. What they didn't have was a request ID in a single log line anywhere in the codebase — every log statement was a hand-written sentence, format inconsistent across call sites, none of them tagged with anything that identified which specific request produced it. Finding the actual failing requests among several million unstructured log entries meant manually eyeballing timestamps near 2:14 PM and guessing which lines belonged together. It took 45 minutes, most of it spent squinting at a log viewer, not fixing anything. The same incident, with a request ID in every log line, would have taken under 5 minutes: filter the metrics dashboard's error spike down to a handful of request IDs, then filter the log stream to exactly those IDs, and read the full story of what each one did, in order, with nothing extra in the way. Nothing about the metrics was the problem — the dashboards did their job perfectly. The gap was entirely in the logs' inability to be correlated back to a specific request.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>An unstructured log line is human-readable but machine-hostile — aggregating or searching on it requires fragile string parsing.</li>
<li>A structured log line is a record with named, consistent fields (usually JSON) — queryable and aggregable by any field, at the modest cost of being less pleasant to eyeball raw.</li>
<li>A request ID, present on every log line a request produces, is the specific mechanism that makes correlating metrics → traces → logs actually work — without it, a dashboard can tell you something broke and still leave you unable to find the exact failing requests.</li>
</ul>
</div>

---

## Part 2: The Four Golden Signals

### Where the framework comes from

Google's SRE book named four **golden signals** — the minimum set of metrics any service should emit to reason about its health without staring at logs first. They're not the only metrics worth having, but they're the floor: if a service emits nothing else, it should emit these four.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">golden-signals.txt</span>
</div>
<pre><code>LATENCY    how long requests take -- tracked SEPARATELY for successful
           and failed requests, because a fast failure and a slow
           failure are different problems with different causes

TRAFFIC    how much demand the service is under right now
           (requests per second, or whatever unit fits the service)

ERRORS     the rate of requests that failed
           (not just a raw count -- a rate, relative to traffic)

SATURATION how "full" the service is -- CPU, memory, queue depth,
           connection pool usage -- the signal that warns you
           BEFORE capacity runs out, not after users see failures</code></pre>
</div>

### Why latency gets split into two numbers, not one

It's tempting to track "average request latency" as a single number. That number quietly mixes together two very different situations: a request that took 4 seconds because it succeeded after doing real, legitimate work, and a request that took 4 seconds because it failed slowly — timed out waiting on a downstream dependency, retried, and *then* failed. Tracking successful and failed latency as two separate distributions (not one blended average) is what lets you tell those apart. A service where failures fail *fast* is behaving very differently — and needs a very different fix — from one where failures fail *slow*, and a single merged latency number erases that distinction entirely.

### Why saturation is the one that gets skipped

Latency, traffic, and errors all describe symptoms users can already feel. Saturation is different: it's the signal that's supposed to warn you *before* users feel anything. A queue depth climbing steadily, a connection pool sitting at 95% utilization, memory creeping toward its limit — none of these are failures yet. They're the leading indicator of a failure that hasn't happened. Teams that skip saturation instrumentation because "it's not causing errors right now" lose exactly the warning that would have let them scale up, shed load, or investigate before the errors started, not after.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>The four golden signals are latency, traffic, errors, and saturation — the minimum metric set any service should emit.</li>
<li>Latency should be tracked separately for successful vs. failed requests — a fast failure and a slow failure are different problems.</li>
<li>Saturation is the leading indicator that warns you before capacity runs out and users start seeing failures — not a symptom users already feel, like the other three.</li>
</ul>
</div>

---

## Part 3: What to Actually Instrument — and the Cost of Instrumenting It

### One span per external call, not one lump per request

A request handler that does five things — checks a cache, queries a database, calls a downstream service, calls an LLM, writes an audit log — and gets measured as a single "request took 2.3 seconds" timer tells you almost nothing useful when that request is slow. Which of the five things took 2 of those 2.3 seconds? You can't tell from one number. The practical rule: **every external call a service makes should get its own span or timer**, not just the whole request as one lump measurement. A database query, a downstream service call, and an LLM API call are each a candidate for their own dedicated span — because "the request was slow" and "the database query inside the request was slow" are different amounts of information, and only the second one tells an on-call engineer where to actually look.

This connects directly to Session 10.1's **self-time** concept: once every external call has its own span, you can compute a request's self-time — the portion of total duration *not* accounted for by any child span, i.e., the service's own handler logic, serialization, and routing overhead. Self-time is only computable at all if the child spans exist in the first place. Skip the per-call instrumentation, and "self-time" isn't a number you can produce — it's the whole undifferentiated request duration, with no way to separate "our code was slow" from "something we called was slow."

### Instrumentation has a cost — this is a design decision, not a checklist

It's tempting, once you see the value of a span per external call, to conclude that more spans are always better — instrument every function, every loop iteration, every internal helper. That's a mistake in the other direction. Every span and every log line has a real cost: storage (a high-traffic service generating a dozen extremely fine-grained spans per request multiplies its telemetry volume, and that volume is billed, stored, and has to be queried later), and a small but real latency and CPU tax on the service itself, paid on every single request whether anyone ever looks at that span or not.

Instrumentation is therefore a **design decision requiring judgment**, not a rule to maximize. The practical question for any candidate span isn't "could this be useful someday" — almost anything could be. It's "is this one of the handful of operations whose duration or failure would actually change what an on-call engineer does next." External calls (network round-trips, calls that cross a service boundary) are almost always worth their own span, because their latency varies independently of the rest of the request and their failure modes are genuinely different from the service's own code. A tight internal loop over in-memory data usually isn't — its duration is predictable, cheap, and rarely the actual source of a production incident.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Every external call — a database query, a downstream service call, an LLM API call — should get its own span, not one lump "the request was slow" measurement.</li>
<li>Per-call spans are what make Session 10.1's self-time concept computable at all — self-time is what's left over once every child span is subtracted out.</li>
<li>Instrumentation has real overhead (storage cost, a latency/CPU tax on every request) — "instrument literally everything" is the wrong default; the question is which operations' duration or failure would actually change what an on-call engineer does next.</li>
</ul>
</div>

---

## Part 4: Why This Matters More for AI Infrastructure

### An LLM call is not a typical external call

Everything in Part 3 argued that external calls deserve their own spans. An LLM API call deserves more than that — it deserves a **dedicated span type**, distinct from a generic "external call" span, because its behavior breaks two assumptions that hold for a typical database or downstream-service call:

- **Latency profile.** A database query that takes 800ms is usually a sign something is badly wrong. An LLM call that takes 800ms — or several seconds — can be completely normal, a function of prompt length, model size, and generation length, not a symptom of a problem. Lumping LLM calls into the same span category as database calls means every dashboard, alert threshold, and percentile calculation built for "external call latency" is now calibrated for the wrong distribution.
- **Cost varies per call.** A typical API call's cost doesn't meaningfully depend on the content of the request — a database query costs roughly the same whether it returns 10 rows or 10,000. An LLM call's cost depends directly on token count, in both directions: a longer prompt and a longer generated response both cost more, and that cost varies request to request in a way ordinary infrastructure calls simply don't.

### What an LLM span actually needs to capture

A generic external-call span records duration and success/failure. An LLM span needs both of those *plus*: input token count, output token count, and an estimated cost for that specific call (computed from the token counts and the model's per-token pricing). Without those fields captured at instrumentation time, per-call cost is unrecoverable later — you can't reconstruct "how much did this specific request cost" after the fact from a duration number alone, because duration and cost aren't the same axis for an LLM call the way they roughly are for a typical API call.

<details class="go-deeper">
<summary>Go Deeper: why capture cost per call instead of just totaling API bills later?</summary>
<p>
A monthly bill from an LLM provider tells you the total spent — it doesn't tell you which endpoint, which customer, or which specific request drove that spend. Capturing token counts and estimated cost at the moment of the call, tagged with the same request ID as everything else that request did, is what makes it possible to later ask "which feature is actually expensive" or "did this one customer's usage pattern spike our costs this week" — the same correlation problem Part 1 solved for debugging (request ID ties log lines together) applies directly to cost attribution. Get the per-call capture right now, and cost-per-feature, cost-per-customer, and budget-alerting all become queries over data you already have. Skip it, and you're back to guessing from an aggregate bill after the fact — exactly the problem Session 10.4 tackles directly when it builds real token-cost tracking on top of this instrumentation.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>An LLM call needs its own dedicated span type, not a generic "external call" label — its latency profile (seconds, not milliseconds) is fundamentally different from a typical database or service call.</li>
<li>An LLM call's cost varies per call based on token count, unlike most API calls, whose cost is roughly constant regardless of request content.</li>
<li>An LLM span needs to capture token counts and estimated cost at call time, not just duration — that per-call data is what makes cost attribution possible later, and is exactly what Session 10.4 builds on.</li>
</ul>
</div>

---

## Points to Remember

- **Structured logging (consistent, named JSON fields) beats unstructured free text** because it's queryable and aggregable by any field, at the modest cost of being slightly less pleasant to eyeball raw.
- **A request ID on every log line is the single most important field** — it's the concrete mechanism that makes correlating metrics, traces, and logs actually work operationally, not just conceptually.
- **The four golden signals — latency, traffic, errors, saturation — are the minimum metric set any service should emit**, with successful and failed latency tracked as separate distributions, not one blended average.
- **Saturation is the leading indicator that warns you before capacity runs out**, unlike the other three signals, which describe symptoms users can already feel.
- **Every external call should get its own span** — a database query, a downstream call, an LLM call — because "the request was slow" doesn't tell you which of several things was actually slow, and per-call spans are what make self-time computable at all.
- **Instrumentation has real overhead (storage cost, a latency/CPU tax)** — deciding what to instrument is a judgment call about what would actually change an on-call engineer's next move, not a checklist to maximize.
- **An LLM call needs its own dedicated span capturing token counts and estimated cost**, not just duration, because its latency profile and its cost-per-call both behave fundamentally differently from a typical external call.

---

## Quick Check: Fill in the Blanks

1. A __________ ID on every log line is what makes it possible to correlate a trace back to the exact log lines one specific request produced.
2. The four golden signals are latency, traffic, errors, and __________.
3. Latency should be tracked separately for successful and __________ requests, because a fast failure and a slow failure are different problems.
4. __________ is the golden signal that warns you before a service runs out of capacity, rather than after users see failures.
5. Every external call a service makes should get its own __________, not just one lump measurement for the whole request.
6. An LLM call's __________ varies per call based on token count, unlike most typical API calls.

**Answers:** 1. request (or trace) — 2. saturation — 3. failed — 4. Saturation — 5. span (or timer) — 6. cost

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-10/session-10.2-quiz.md`](../../assessments/quizzes/week-10/session-10.2-quiz.md) · Answer key: [`assessments/answer-keys/week-10/session-10.2-quiz-answers.md`](../../assessments/answer-keys/week-10/session-10.2-quiz-answers.md)

Interview-style questions for this topic:

1. *"What's the practical difference between structured and unstructured logging, and why does a request ID matter more than any other field?"*
2. *"Name the four golden signals and explain why latency for successful and failed requests should be tracked as two separate numbers."*
3. *"Why should a database query and an LLM API call each get their own span instead of one lump 'request duration' measurement?"*
4. *"Instrumentation isn't free — what's the actual cost of over-instrumenting a service, and how would you decide what's worth measuring?"*
5. *"Why does an LLM API call need its own dedicated span type instead of being logged as a generic external call?"*

---

## Core path — guided activity

**Build an instrumented-service log analyzer.** You'll work with `request_log.json`, a fixture simulating 40 requests to a small service, each with sub-operations (a cache check, a database lookup, an LLM call) carrying pre-set durations, success/failure outcomes, and — for LLM calls — token counts and cost. You'll implement three functions: one that emits a structured JSON log line per operation (with a consistent `request_id` field), one that computes the four golden signals from the simulated request data, and one that correlates a given request ID back to its full structured log trail — demonstrating concretely why a request ID is what makes that correlation possible at all. Full instructions: [`codebase/exercises/week-10/session-10.2/`](../../codebase/exercises/week-10/session-10.2/).

## Pro path — extended challenge

You'll design a **structured-logging schema and golden-signal dashboard** for a service given its current unstructured log output and a postmortem describing a real incident where correlation took 45 minutes — deciding exactly which fields belong on which events, what to alert on, and, just as important, what *not* to instrument given the real overhead trade-off. Full instructions: [`chapters/session-10-2-instrumenting-a-service/project/index.html`](../../chapters/session-10-2-instrumenting-a-service/project/index.html).

## What's next

Session 10.3 — **SLOs, SLAs & Error Budgets** — takes the golden signals this session just built and asks the next question: how much of this you can afford to get wrong, on purpose, before it counts as a real problem — turning error rate and latency into an explicit, spendable budget instead of a number you just watch.
