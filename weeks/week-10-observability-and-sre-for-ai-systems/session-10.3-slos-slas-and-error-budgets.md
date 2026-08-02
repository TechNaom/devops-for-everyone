# Session 10.3: SLOs, SLAs & Error Budgets

**Week:** 10 — Observability & SRE for AI Systems
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Session 10.1 gave you the three pillars — metrics, logs, traces — and Session 10.2 turned that into real instrumentation: you can now actually *measure* latency, error rate, and traffic for a live service, not just talk about them in the abstract. A dashboard full of accurate numbers is progress, but it isn't a decision-making tool by itself. Staring at "p99 latency: 340ms, error rate: 0.4%" tells you what's happening; it doesn't tell you whether that's fine, whether it's an emergency, or whether it's safe to ship the risky feature the product team wants out this week. This chapter turns Session 10.2's measurements into an actual framework for deciding — SLIs, SLOs, SLAs, and the error budget math that lets two teams with genuinely different risk tolerances have the same conversation instead of two different ones, using shared numbers instead of unstated assumptions.

---

## Part 1: SLI, SLO, SLA — In the Order They're Actually Derived

These three terms get used interchangeably in casual conversation, which is exactly how a team ends up arguing about "reliability" without realizing they're arguing about three different things. They form a chain, and each one is built directly on top of the one before it — get the order backwards and none of the rest of this chapter's math means anything.

### SLI: the thing you actually measure

A **Service Level Indicator (SLI)** is a specific, measured metric — a number your Session 10.2 instrumentation actually produces, right now, from real traffic. "Percentage of requests served in under 200ms, computed from the last hour of request logs" is an SLI. So is "percentage of requests that returned a 2xx status code." An SLI is not a goal and not a promise — it's a fact about what already happened, computed directly from the metrics, logs, or traces you instrumented in the last session. If you can't compute it from data you're already collecting, it isn't an SLI yet; it's a wish.

<div class="what-is">
<span class="label">What is... a good SLI, precisely?</span>
A good SLI is a ratio: good events divided by total valid events, over some window — "requests under 200ms" divided by "all requests," not a raw count. Raw counts don't survive changes in traffic volume (100 slow requests means something very different at 100 requests/day versus 100,000/day), but a ratio does. This is exactly why Session 10.2's instrumentation matters here: you need both the numerator (requests meeting the bar) and the denominator (all valid requests) coming from the same reliable measurement, or the ratio itself is untrustworthy.
</div>

### SLO: the internal target you set for that indicator

A **Service Level Objective (SLO)** is a target the team sets for itself, for a specific SLI, over a specific window — "99.5% of requests under 200ms, measured over a rolling 30 days." An SLO doesn't measure anything on its own; it's a goal layered on top of an SLI that already does the measuring. Setting an SLO is a genuine decision with trade-offs: a stricter SLO (99.99%) demands more engineering investment in reliability and leaves less room for risky changes; a looser one (99%) is cheaper to hit but tolerates more user-facing pain. Nothing about the SLI tells you which target is correct — that's a judgment call the team makes based on what the service is for and what users actually need.

### SLA: the SLO turned into an external, often contractual, promise

A **Service Level Agreement (SLA)** takes an SLO and turns it into a promise made *to customers* — typically contractual, typically with financial penalties (service credits, refunds) if it's missed. Critically, the SLA's target is normally set **looser** than the internal SLO for the same SLI. If the internal SLO is 99.9% and the external SLA promises 99.5%, that 0.4-percentage-point gap isn't slack or sloppiness — it's deliberate insurance. It gives the team room to *notice* an internal SLO breach and fix it before it ever becomes an SLA breach that costs real money and real trust. An SLA breach should be a rare, surprising event that triggers a postmortem — not something that happens routinely because the internal and external targets were set to the same number.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">sli-slo-sla-chain.txt</span>
</div>
<pre><code>SLI  (measured fact, from Session 10.2's instrumentation)
  "97.8% of requests were served under 200ms in the last 30 days"

SLO  (internal target, set BY the team, FOR the team)
  "we will keep this SLI at or above 99.5%, measured over a rolling 30 days"
                                     |
                                     |  deliberately stricter --
                                     |  this gap is the team's early-warning room
                                     v
SLA  (external, often contractual promise, made TO customers)
  "we promise this SLI stays at or above 99.0%, or you get a service credit"</code></pre>
</div>

<div class="real-world">
<span class="label">Why the SLO has to be stricter than the SLA</span>
Imagine the internal SLO and the external SLA were both set to exactly 99.0%. The moment the team's own reliability target is breached, the customer-facing contractual promise is *also* breached, simultaneously — there was never any warning window at all. Setting the SLO stricter (say, 99.5% internal against a 99.0% external promise) means the team gets a genuine, actionable signal — "we've slipped below our own bar" — while there's still real room (99.5% down to 99.0%) left before a customer notices anything or a financial penalty triggers. The SLO isn't a nicer-sounding version of the SLA; it's a trip wire set intentionally closer than the cliff edge.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>An SLI is a measured fact — a ratio computed from real instrumentation, not a goal or a promise.</li>
<li>An SLO is an internal target set for an SLI, over a specific window — a team decision with real trade-offs, not a measurement.</li>
<li>An SLA turns an SLO into an external, often contractual promise — deliberately set looser than the SLO so an internal breach gives the team room to fix things before a customer-facing, often financially penalized breach happens.</li>
</ul>
</div>

---

## Part 2: Error Budgets — The Actual Math

An SLO of "99.9% availability" implicitly permits 0.1% *unavailability* — and that 0.1% is not a vague tolerance, it's a concrete, spendable quantity called the **error budget**. Turning "always be up" into an actual number is the whole point.

### Computing the budget

Take a 99.9% availability SLO measured over a rolling 30-day window:

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">error-budget-math.txt</span>
</div>
<pre><code>SLO:            99.9% availability, 30-day window
Allowed failure: 100% - 99.9% = 0.1%

30 days in minutes = 30 * 24 * 60 = 43,200 minutes

Error budget = 43,200 minutes * 0.1%
             = 43,200 minutes * 0.001
             = 43.2 minutes of allowed downtime per month</code></pre>
</div>

That's it — no hand-waving. A 99.9% SLO over 30 days means the service is allowed exactly 43.2 minutes of downtime (or SLI-violating time) before the SLO itself is breached. Change the target and the budget changes with it: 99.99% over the same 30 days gives you 4.32 minutes; 99% gives you 432 minutes (7.2 hours). The stricter the SLO, the smaller the budget — which is exactly why an SLO isn't a free target to pick optimistically; every extra "nine" shrinks the room the team has to make mistakes.

### Why "spendable" is the important word

Reframing reliability as a *budget* rather than a vague aspiration changes what happens when things go wrong. "We should always be up" is a feeling nobody can act on precisely — there's no threshold, no trigger, no moment where it clicks from "fine" to "not fine." "We have 43.2 minutes of error budget this month, and we've used 35 of them" is a number. Once the budget for the period is spent, that's a mechanical, specific trigger — not a vague sense of unease — for slowing down releases, prioritizing reliability work over new features, or freezing non-critical deploys until the window rolls forward and the budget resets. It turns "should we ship this" from a political argument between people with different unstated risk tolerances into a lookup against a shared number.

<div class="real-world">
<span class="label">Worked scenario: a bad deploy eats most of the month's budget</span>
A team runs a service with a 99.9% monthly availability SLO — 43.2 minutes of error budget, recomputed fresh at the start of each 30-day window. On day 3 of the window, a bad deploy causes a 35-minute outage before it's caught and rolled back.
<br><br>
<strong>The math:</strong> 43.2 minutes total budget − 35 minutes consumed = 8.2 minutes remaining, with 27 days still left in the window. That's roughly 19% of the budget left, with 90% of the month still to go.
<br><br>
<strong>The decision this triggers:</strong> the team freezes all non-critical deploys for the remaining three weeks of the month. Notice what didn't happen — nobody had to argue for this. Nobody needed to convince a skeptical product manager that "we should be more careful right now" using a gut feeling. The number made the decision close to uncontroversial: 8.2 minutes is not enough runway to absorb another mistake like the one that just happened, so non-critical risk gets paused until the budget resets. That's the entire value of turning reliability into arithmetic — the argument that used to happen in a meeting now happens once, when the policy thresholds were set, instead of every single time an incident happens.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>An SLO's allowed failure percentage, multiplied by the window's total minutes, gives a concrete error budget — 99.9% over 30 days is 43.2 minutes, not a vague "try to stay up."</li>
<li>A stricter SLO means a smaller budget — every extra nine of reliability shrinks the room for mistakes.</li>
<li>Once the budget is spent, that's a mechanical trigger for slowing releases or freezing deploys — a lookup against a number, not an argument between people with different unstated risk tolerances.</li>
</ul>
</div>

---

## Part 3: The Actual Conversations Error Budgets Enable

The math in Part 2 isn't the point by itself — the point is what it lets two teams *say to each other* that they couldn't say before.

### The brake: a shared, number-backed way to say no

A product team wants to ship a risky feature — a big refactor of the checkout path, a new caching layer, whatever carries real regression risk. An SRE or platform team is worried about reliability. Without an error budget, this is two people arguing from two different, unstated risk tolerances: "I think it's fine" versus "I have a bad feeling about this," and whoever's more senior or more persistent usually wins, regardless of who's actually right. With an error budget, the conversation changes shape entirely: **"we have 30 minutes of error budget left this month, and this feature carries real risk."** That's not an opinion — it's a fact both teams can look at together. The disagreement, if there still is one, becomes a much narrower and more honest one: how risky is this feature, actually, not whether caution is warranted in the abstract.

### The green light: the half of the concept everyone forgets

Here's the part that gets missed constantly: an error budget is not only a brake. A team that consistently has budget left over every month — burns 10 of its 43.2 minutes and coasts the rest of the way — has **actual, quantified permission to take more risk**. That team can ship faster, try a riskier deployment strategy, push a change that wouldn't have cleared a more cautious bar, specifically *because* the budget says there's room for it. An error budget that only ever gets invoked to slow a team down isn't being used for half of what it's for. The same number that justifies "no, not this month" also justifies "yes, we've earned some slack to move faster" — and a team that only ever hears the first half starts to treat reliability work as pure overhead instead of the thing that actually buys them speed later.

<div class="what-is">
<span class="label">What is... an error-budget policy, concretely?</span>
An error-budget policy is a pre-agreed set of consequences tied to remaining budget thresholds, decided *before* an incident happens — not improvised in the moment under pressure. A simple version: above 50% of the budget remaining, ship normally; between 20% and 50%, require extra review for risky changes; below 20%, freeze non-critical releases entirely. Deciding these thresholds in advance is what makes the later conversation mechanical instead of political — by the time there's an actual incident and an actual feature waiting to ship, the policy already says what happens, and nobody has to argue about it in the moment.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>"We have 30 minutes of error budget left, and this feature carries real risk" replaces two unstated risk tolerances arguing past each other with one shared, number-backed fact.</li>
<li>An error budget is also a green light, not only a brake — a team that consistently has budget left over has quantified permission to ship faster and take on more risk, not just a reason to slow down when things go wrong.</li>
<li>An error-budget policy sets the consequences at each budget threshold in advance, so the decision during a real incident is a lookup, not a negotiation.</li>
</ul>
</div>

---

## Part 4: Why This Matters More for AI Systems

Session 10.1 made this point about the three pillars, and it applies with even more force here: **what should the SLI even *be* for an AI system?**

"Did the API call return 200 OK in under 2 seconds" is a perfectly reasonable SLI — and it's necessary. It's also not sufficient. A fast, technically successful 200-OK response from an LLM-backed feature can still be a *bad* or *unsafe* answer — hallucinated, ungrounded, off-topic, or something that trips a safety concern — and a traditional latency/availability SLI structurally cannot see any of that. It measures whether the system responded, not whether the response was any good. By a pure uptime-and-latency SLI, a model that confidently makes things up 15% of the time can post a flawless 99.99% SLO track record right up until it says something that costs the company a customer, a lawsuit, or a headline.

<div class="real-world">
<span class="label">A quality SLI, concretely</span>
A genuinely useful SLO for an LLM-backed feature needs at least one SLI that isn't latency or availability at all — for example, "percentage of responses that pass an automated groundedness check against retrieved source documents" or "percentage of responses that don't trigger a safety filter." A workable pairing might look like: 99.5% availability under 2 seconds (the traditional SLI), <em>and</em> 98% of responses pass an automated groundedness/relevance check, both measured over the same rolling window. A response that's fast but ungrounded is a real reliability failure — the system failed to do the one thing it exists to do — even though the traditional SLI would count it as a perfect, on-time success.
</div>

<details>
<summary>Go Deeper: if a quality SLI needs an automated check, doesn't that check itself need to be trustworthy?</summary>
<p>
Yes, and this is a real, compounding problem, not a footnote. An automated groundedness or safety check is itself a piece of software (often another model) that can be wrong — it can pass a bad response or flag a good one. This doesn't mean quality SLIs are a dead end; it means the automated check needs its own validation against a human-labeled sample on some regular cadence, the same way any measurement instrument needs periodic calibration. The alternative — no quality SLI at all, because the check that would produce one isn't perfect — is strictly worse: it means shipping a system with zero visibility into the one failure mode that matters most for an AI feature, in exchange for avoiding a solvable trustworthiness problem in the checker itself. Session 12.4 builds evaluation pipelines properly; this session's point is narrower — a quality-based SLI belongs in the SLO set at all, imperfect measurement and all, because its absence is a bigger blind spot than its imperfection.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>"200 OK in under 2 seconds" is a necessary SLI for an AI feature but not a sufficient one — it cannot see a fast, confidently wrong answer.</li>
<li>A genuinely useful SLO set for an LLM-backed feature includes at least one quality-based SLI — a groundedness or safety-filter pass rate — alongside the traditional latency/availability SLI.</li>
<li>A quality SLI's automated check is imperfect and needs its own periodic validation, but that's a reason to calibrate it, not a reason to skip having a quality SLI at all.</li>
</ul>
</div>

---

## Points to Remember

- **An SLI is a measured fact, an SLO is a team-set target for that fact, and an SLA is that target turned into an external, often contractual, promise** — each is built directly on the one before it, and getting the order backwards makes the rest of this framework meaningless.
- **The SLO is deliberately set stricter than the SLA** so an internal breach gives the team room to notice and fix a problem before it becomes a rare, surprising, often costly SLA breach.
- **An error budget is the SLO's allowed failure percentage turned into concrete minutes** — 99.9% over 30 days is exactly 43.2 minutes, not a vague aspiration.
- **A spent error budget is a mechanical trigger for slowing releases or freezing deploys** — a lookup against a shared number, not a political argument between teams with different unstated risk tolerances.
- **An error budget is also a green light, not only a brake** — a team with budget consistently left over has quantified permission to ship faster and take on more risk.
- **An error-budget policy sets the consequences at each threshold in advance**, so the decision during a real incident is a lookup, not a negotiation improvised under pressure.
- **A pure latency/availability SLI cannot see a fast, confidently wrong AI response** — a genuinely useful SLO set for an LLM-backed feature needs at least one quality-based SLI alongside it.

---

## Quick Check: Fill in the Blanks

1. An __________ is a measured fact, computed directly from instrumentation — not a goal and not a promise.
2. An __________ is an internal target a team sets for a specific SLI, over a specific window.
3. An __________ turns an SLO into an external, often contractual, promise to customers — usually set looser than the internal target.
4. A 99.9% availability SLO over a 30-day window (43,200 minutes) allows an error budget of __________ minutes.
5. Once an error budget is spent, that's a __________ trigger for slowing releases or freezing deploys, not a vague feeling.
6. An error budget with room left over isn't just a brake — it's also a __________, giving a team quantified permission to take more risk.

**Answers:** 1. SLI — 2. SLO — 3. SLA — 4. 43.2 — 5. mechanical — 6. green light

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-10/session-10.3-quiz.md`](../../assessments/quizzes/week-10/session-10.3-quiz.md) · Answer key: [`assessments/answer-keys/week-10/session-10.3-quiz-answers.md`](../../assessments/answer-keys/week-10/session-10.3-quiz-answers.md)

Interview-style questions for this topic:

1. *"Explain the difference between an SLI, an SLO, and an SLA — precisely, and in the order they're derived from one another."*
2. *"Why is an SLO normally set stricter than the corresponding SLA for the same indicator? What would go wrong if they were set to the same number?"*
3. *"Walk through the actual arithmetic of an error budget for a 99.9% monthly availability SLO, and explain what happens, concretely, once that budget is spent."*
4. *"What's a conversation an error budget enables that two teams couldn't have without it — and what's the half of the concept most people forget?"*
5. *"Why is 'the API returned 200 OK in under 2 seconds' not a sufficient SLI for an LLM-backed feature, even though it's a necessary one?"*

---

## Core path — guided activity

**Build an error-budget calculator and policy decider.** You'll write a small Python script that takes an `slo_config.json` (target percentage, measurement window in days) and an `incident_log.json` (a list of incidents with start/end timestamps) and implements three functions: computing the total error budget in minutes for the window, computing how much of that budget the incident log actually consumed, and deciding a policy verdict — `BUDGET_OK`, `BUDGET_LOW - reduce release risk`, or `BUDGET_EXHAUSTED - freeze non-critical releases` — based on the percentage of budget remaining, including the case where consumption has gone past 100% of the budget entirely. Full instructions: [`codebase/exercises/week-10/session-10.3/`](../../codebase/exercises/week-10/session-10.3/).

## Pro path — extended challenge

You'll design the **full SLI/SLO set for a customer-facing LLM feature** — including at least one quality-based SLI, not just latency and availability — set the error-budget policy thresholds and their consequences, and work through what should actually happen given a specific incident history that includes both an infrastructure outage and a quality regression the traditional SLI never would have caught. Full instructions: [`chapters/session-10-3-slos-slas-and-error-budgets/project/index.html`](../../chapters/session-10-3-slos-slas-and-error-budgets/project/index.html).

## What's next

Session 10.4 — **Observability for AI Systems** — takes the pillars and the SLO framework from this session and applies them to what's specifically different about AI-serving infrastructure: token-cost tracking, latency percentiles per model, and drift/hallucination monitoring as first-class signals, not afterthoughts bolted onto a dashboard built for ordinary web services.
