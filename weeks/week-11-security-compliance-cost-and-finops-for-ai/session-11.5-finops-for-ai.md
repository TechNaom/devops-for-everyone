# Session 11.5: FinOps for AI

**Week:** 11 — Security, Compliance, Cost & FinOps for AI
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Sessions 11.1 through 11.4 covered securing AI infrastructure — shifting security left, secrets, supply chain, and defending against prompt injection at the infra layer. This chapter turns to a different kind of risk that gets far less attention until it's already expensive: cost. A team can have airtight secrets management and a fully signed supply chain and still get blindsided by a GPU bill that's 4x what anyone expected, for reasons nobody can explain, because nobody built the machinery to explain it. AI infrastructure cost isn't just "cloud cost, but more of it" — it behaves differently enough, structurally, that the FinOps practices teams already know for a fleet of autoscaling CPU web servers don't transfer unchanged. A GPU sitting at 15% utilization costs almost exactly what it costs at 95% utilization, which has no real analog in a world of cheap, fast-autoscaling CPU boxes. A token-metered LLM API call's cost varies request to request in a way a flat per-hour compute cost never did. This chapter covers three things: why the cost structure itself is different, how to actually optimize GPU spend given that structure, and how to turn "the LLM bill" from one opaque number into something a specific team can be held accountable for — which sets up Session 11.6's cost-attribution dashboard build.

---

## Part 1: Why AI Infrastructure Cost Is Structurally Different

### The idle-GPU problem

A typical CPU-based web service scales cheaply with load: traffic drops overnight, an autoscaler shrinks the fleet from 20 replicas to 2, and the bill shrinks with it — the infrastructure's cost roughly tracks its usage. A GPU-backed model-serving pod does not behave this way by default. An on-demand A100 instance costs the same **whether it's serving 95% of its compute capacity or 15% of it** — the meter runs on wall-clock time the instance is allocated, not on how much of the chip is actually doing useful work. A GPU node running at $3.60/hr costs $86.40/day and roughly $2,592/month regardless of whether it's constantly saturated or mostly idle waiting for the next request. A CPU box at similar idle levels barely costs anything, because the autoscaler already removed it from the fleet. This is the single most important structural fact in AI FinOps: **idle GPU capacity is not cheap idle capacity — it's full-price idle capacity**, and a team that manages GPU spend with CPU-era intuitions ("traffic's low right now, we're probably fine") is quietly paying full price for capacity nobody is using.

<div class="what-is">
<span class="label">What is... GPU utilization, precisely, in a cost context?</span>
GPU utilization here means the percentage of the GPU's compute (and often, separately, its memory bandwidth) actually doing useful inference work at a given moment, versus sitting idle waiting for the next request or the next batch to fill. A GPU allocated to a service but running at 15% utilization is not "15% as expensive" as one running at 95% — the instance's hourly cost is fixed the moment it's provisioned, so utilization is really a measure of how much of that fixed cost is buying real work versus buying nothing. Every optimization technique in Part 2 — right-sizing, batching, autoscaling to zero — is, underneath, a different strategy for closing the gap between allocated capacity and utilized capacity.
</div>

### Token-metered cost is variable in a way flat compute cost never was

The second structural difference sits on the API-consumption side. A traditional service's cost per request is roughly fixed — the same endpoint doing roughly the same work costs roughly the same amount of compute-seconds every time it's called. An LLM API call's cost is **genuinely variable per request**, because it's billed by token count, and token count depends on what's actually in that specific request: a short factual question costs a fraction of a cent, while a request carrying 8,000 tokens of retrieved context (Session 12.2's RAG territory) and generating a long structured response can cost 50-100x more, on the same endpoint, same model, same team. "Cost per request" stops being a number you can estimate once from a load test and reuse — it's a distribution, and a wide one, which means monitoring "average cost per request" alone can hide a small number of extremely expensive outlier requests driving a disproportionate share of the bill.

<div class="real-world">
<span class="label">A concrete token-cost calculation</span>
A model API prices input tokens at $0.50 per million and output tokens at $1.50 per million — a realistic order of magnitude for a mid-tier hosted model. A single request with a 3,000-token prompt (system instructions plus retrieved context) and an 800-token response costs: (3,000 / 1,000,000) × $0.50 = $0.0015 for input, plus (800 / 1,000,000) × $1.50 = $0.0012 for output, for a total of **$0.0027 per request** — well under a third of a cent. That looks negligible until it's multiplied by volume: 50,000 of these requests in a day is $135/day, or roughly $4,050/month, from what still reads, at the single-request level, like an inconsequential number. Compare a second, much shorter-context feature on the same API — a 500-token prompt and 150-token response, costing $0.000475/request — run 200,000 times a day: $95/day. Both features roll up into the same aggregate "LLM API bill" line item unless something breaks it apart, and the aggregate number alone can't tell you that the *first* feature, despite 4x fewer requests, is actually the more expensive one to operate.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A GPU costs roughly the same whether it's 15% or 95% utilized — idle GPU capacity is full-price idle capacity, unlike a CPU fleet that autoscales its cost down with its load.</li>
<li>Token-metered API cost is genuinely variable per request, driven by how many tokens that specific request actually used — "cost per request" is a wide distribution, not a roughly-fixed number the way a traditional endpoint's compute cost is.</li>
<li>A worked example: a request costing $0.0027 looks negligible alone, but at 50,000 requests/day that's $4,050/month — and a second feature with 4x more requests can still cost less overall, a fact the aggregate bill alone can't show.</li>
</ul>
</div>

---

## Part 2: GPU Cost Optimization

Given Part 1's structural problem — allocated GPU capacity costs full price whether or not it's being used — GPU cost optimization is really four different strategies for closing the gap between what's allocated and what's actually used.

### Spot / preemptible instances

Cloud providers sell spare GPU capacity at a steep discount — often 60-70% off on-demand pricing — with the catch that it can be reclaimed on short notice (commonly around two minutes) if the provider needs the capacity back. An A100 at $3.60/hr on-demand might be available as spot capacity around $1.25/hr. This is close to free money for **stateless, checkpointable batch workloads** — nightly fine-tuning jobs, offline evaluation runs, bulk embedding generation — where a reclaimed instance just means resuming from the last checkpoint on a new node. It's a much riskier default for latency-sensitive, real-time serving, where an instance disappearing mid-request without a warm fallback pool turns a cost optimization into an availability incident.

### Right-sizing instance type to model size

Provisioning an 80GB A100 to serve a 7B-parameter model that needs roughly 16GB of VRAM wastes the other 64GB of capacity that a smaller instance type, or a second and third model replica packed onto the same card, could otherwise be using. Right-sizing means matching the GPU's memory and compute profile to what the model actually needs — serving that same 7B model on a 24GB A10G instance at roughly a third of the A100's hourly cost, or packing multiple lighter models onto shared A100 capacity instead of giving each one its own full card. The failure mode this corrects is the same instinct that over-provisions CPU instances "to be safe" — except the cost of over-provisioning a GPU is much larger in absolute dollar terms per unit of waste.

### Batching to raise utilization

Serving inference requests one at a time — as they arrive, no grouping — leaves a GPU doing a lot of waiting relative to computing, because a single request rarely saturates the chip's parallel compute capacity. Batching groups multiple requests together into a single forward pass, dramatically raising the amount of useful work happening per unit of allocated GPU time.

<div class="real-world">
<span class="label">A concrete before/after batching calculation</span>
An A100 at $3.60/hr, serving requests unbatched, handles roughly 500 requests/hour at around 20% GPU utilization — most of the chip's capacity sits idle between individual requests. Cost per request: $3.60 / 500 = <strong>$0.0072/request</strong>. The same GPU, same model, with requests grouped into batches of 16 before each forward pass, handles roughly 2,000 requests/hour at around 78% utilization. Cost per request: $3.60 / 2,000 = <strong>$0.0018/request</strong> — a 4x reduction, tracking almost exactly the roughly 4x increase in utilization, because the GPU's fixed hourly cost is now buying four times as much completed work. The trade-off batching introduces is latency: a request now waits, at most, for its batch to fill (or a timeout to trigger) before processing starts, so batching is a genuine throughput/latency trade a team has to make deliberately, tuned to how latency-sensitive the specific endpoint actually is — not applied uniformly everywhere by default.
</div>

### Autoscaling GPU pools down to zero when idle

The most direct fix to Part 1's idle-GPU problem is not letting a GPU sit idle at all: scaling the pool down to zero instances when there's no traffic to serve, rather than keeping a minimum warm fleet around the clock "just in case." A GPU pool backing a nightly batch job that only actually runs for 4 hours out of 24, kept warm the full 24 hours, costs roughly $2,592/month; scaled to zero for the idle 20 hours, it costs closer to $2,592 × (4/24) ≈ **$432/month** — an 83% reduction. The catch, and it's a real one, is cold-start cost: unlike a stateless CPU container, spinning a GPU replica back up from zero can mean loading multi-gigabyte model weights onto the card before it can serve a single request, the same reload cost Session 10.5's "12-minute rollback" story describes for a model-version revert. Scaling to zero is the right call for predictable, latency-tolerant batch workloads; scaling a *real-time* serving pool to literal zero, with no warm standby at all, can turn the first request after an idle period into a multi-minute wait — which is a decision that has to be made deliberately against the service's actual SLO (Session 10.3), not applied blindly because it looks good on a cost dashboard.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Spot/preemptible instances offer roughly 60-70% off on-demand GPU pricing in exchange for reclaim risk — a strong fit for checkpointable batch work, a risky default for real-time serving without a fallback.</li>
<li>Right-sizing matches GPU memory/compute capacity to what the model actually needs, instead of over-provisioning "to be safe" the way teams often do with CPU instances, at a much higher dollar cost per unit of waste.</li>
<li>Batching raised a worked example from 20% to 78% utilization and cut cost-per-request from $0.0072 to $0.0018 — a 4x reduction that tracks the utilization gain — at the cost of added per-request latency.</li>
<li>Autoscaling to zero cut a worked example's monthly cost by 83% for a predictable batch workload, but real-time serving pools need a deliberate SLO-driven decision, not a blind default, because scaling from zero can mean a multi-minute cold-start reload.</li>
</ul>
</div>

---

## Part 3: Token-Cost Attribution

### Why one aggregate number isn't actionable

Watching "the LLM API bill" as a single monthly number tells a team it went up or down, but not *why*, and not *what to do about it*. A bill that jumped 40% month over month could mean one team shipped a popular new feature that's genuinely worth the cost, or it could mean one runaway job is quietly burning money nobody's watching — and an aggregate number cannot tell those two situations apart. **Token-cost attribution** means breaking that one number down by dimension — per team, per feature, per customer — so the bill becomes a set of specific, actionable line items instead of one opaque total. This requires the same discipline as attributing cloud cost by tag in a traditional FinOps practice, applied to LLM usage specifically: every request needs enough metadata attached (which team's service made the call, which feature triggered it, which customer or tenant it was serving) for the billing data to be sliced along those lines after the fact.

<div class="what-is">
<span class="label">What is... cost attribution, precisely, versus just cost monitoring?</span>
Cost monitoring answers "how much did we spend, and is it going up." Cost attribution answers "which specific team, feature, or customer is responsible for that spend, and is *their* number going up." The difference matters because only attribution produces an action anyone can actually take — you can't ask a team to optimize a number you can't show belongs to them, and you can't credibly bill a customer's usage-based tier without being able to prove which requests were theirs. Attribution is a prerequisite for both showback and chargeback (Part 4); without it, neither model is possible, only aspirational.
</div>

<div class="real-world">
<span class="label">The unattributed shared cluster spike</span>
Six teams share an 8-node GPU cluster for model inference and fine-tuning jobs, provisioned as one shared pool with no per-team resource tagging and no per-job cost attribution — every team submits jobs to the same scheduler, and the cluster's monthly bill lands as a single line item with no breakdown. One Saturday, the cluster's spend spikes $18,000 above its typical weekend baseline. There's no job-level tagging, no per-team quota, and no attribution dashboard — so when the finance team asks which team's workload caused it, the honest answer is nobody can say. Every team is asked to check their own job logs; two teams report nothing unusual; the rest don't have clean-enough logging to answer confidently either way. The spike is never conclusively traced to a cause, the $18,000 is absorbed as an unexplained anomaly, and — because nothing about the underlying gap actually got fixed, only the specific incident got closed out — a similar spike recurs the following month, equally untraceable. The technical fix (a runaway or misconfigured job on shared infrastructure) and the FinOps fix (per-team or per-job cost tagging, so the *next* spike is attributable within minutes instead of unexplainable indefinitely) are two different fixes, and this cluster had done neither.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A single aggregate LLM bill number can't distinguish "a popular feature that's genuinely worth its cost" from "a runaway job nobody's watching" — both look like the same rising number.</li>
<li>Token-cost attribution breaks the bill down per team, feature, or customer by attaching enough metadata to each request that spend can be sliced after the fact — the same discipline as cloud cost tagging, applied to LLM usage.</li>
<li>Attribution is a prerequisite for both showback and chargeback (Part 4) — without it, you can't credibly ask a team to own a number, or bill a customer for usage you can't prove was theirs.</li>
<li>An unattributed shared GPU cluster's $18,000 weekend spike was never traced to a cause and recurred the following month — the underlying attribution gap, not just that one incident, was the real unresolved problem.</li>
</ul>
</div>

---

## Part 4: Showback vs. Chargeback

Once attribution (Part 3) exists, an organization has to decide what to *do* with a per-team cost number, and there are two established models, with a real trade-off between them.

**Showback** means teams can see their own cost — a per-team, per-feature dashboard broken out from the aggregate bill — but nobody's budget is actually debited for it. It's visibility without financial consequence. **Chargeback** means a team's cost is actually billed against their budget — the number isn't just visible, it's real money moving against a real cost center, the same way a traditional department gets charged for its own cloud spend.

### The real trade-off

Chargeback drives behavior change in a way showback alone usually doesn't — a team watching a dashboard they're not accountable for tends to deprioritize optimizing it against every other roadmap item competing for attention, while a team whose actual budget shrinks because of unoptimized token usage has a direct incentive to fix it. But chargeback only works if the underlying attribution is **accurate and trusted** — the moment a team can point to a plausible case where the numbers being billed to them don't reflect their actual usage (a shared-cluster job misattributed, a batching change that shifted cost between features in a way the tagging didn't catch), chargeback stops being a behavior-change mechanism and starts being a recurring dispute, consuming exactly the kind of cross-team trust and time that showback, with nothing financially at stake, never has to spend. Showback is the safer default when attribution is new or still being validated — it gets teams looking at their own numbers and building the habit of caring about them, without the cost of a wrong number turning into a budget fight. Chargeback is worth the operational overhead once attribution has a track record of being right, and the organization is prepared to invest in resolving the disputes that will still occasionally happen even with good data.

<div class="real-world">
<span class="label">A runaway retry loop is a FinOps incident, not just a security one</span>
Session 11.4 covers defending against prompt injection at the infrastructure layer. Consider what happens when that defense has a gap: an agent with tool-calling access gets prompt-injected into a self-referential loop — each tool call's result gets fed back into the next LLM request, and the conversation history keeps growing with every iteration instead of terminating. Nobody notices for roughly 14 hours, because there's no cost-anomaly alert wired to this specific agent's usage — only a generic "the API bill is up this month" view that nobody checks in real time. By the time it's caught, the loop has made around 40,000 additional API requests, with per-request token cost climbing steadily as the accumulating conversation history got resent, in full, on every iteration. Total added cost for the weekend: roughly $22,000. This is worth naming explicitly: the failure that caused the incident is a security gap (Session 11.4's territory — an injected instruction that should have been sandboxed or bounded and wasn't), but the actual damage showed up as a FinOps incident, and the thing that would have caught it faster than a monthly bill review is exactly this chapter's territory — per-agent or per-feature cost attribution with an anomaly threshold, the same kind of automated, fast signal Session 10.2/10.3's golden-signals and burn-rate machinery argues for, applied to cost instead of latency or error rate. A security control and a cost control are, here, the same missing piece of infrastructure.
</div>

<details class="go-deeper">
<summary>Go Deeper: does chargeback ever make sense without perfect attribution?</summary>
<p>
Yes — most real chargeback systems don't wait for perfect attribution, because perfect attribution across every shared resource is often not achievable at reasonable cost. A workable middle ground is charging teams accurately for what's cleanly attributable (their own dedicated model endpoints, their own tagged API usage) while allocating genuinely shared costs (a shared GPU cluster's baseline capacity, shared tooling) by a simpler, disclosed formula — evenly split, or proportional to each team's cleanly-attributed usage as a proxy. The key requirement isn't perfection, it's that the *methodology* is disclosed and consistent, so a team disputing a number is disputing a known, explainable formula rather than an opaque black box — which is most of what keeps chargeback from becoming a recurring trust problem even when attribution is imperfect.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Showback gives teams visibility into their own cost with no budget impact; chargeback actually debits a team's budget for their usage.</li>
<li>Chargeback drives real behavior change but only works if attribution is accurate and trusted — an inaccurate chargeback number turns into a recurring dispute instead of a cost fix.</li>
<li>Showback is the safer default while attribution is new or unvalidated; chargeback is worth the overhead once attribution has a track record of being right.</li>
<li>A prompt-injection-triggered runaway retry loop (Session 11.4's territory) is also a FinOps incident — the fix that catches it fastest is per-agent cost attribution with an anomaly threshold, the same automated-signal discipline Week 10 argues for applied to cost.</li>
</ul>
</div>

---

## Points to Remember

- **GPU cost is structurally different from CPU cost** — an idle GPU costs almost exactly what a saturated one costs, unlike a CPU fleet that autoscales its cost down with its load.
- **Token-metered API cost is genuinely variable per request** — "cost per request" is a wide distribution driven by actual token counts, not a roughly-fixed number the way traditional compute cost was.
- **GPU cost optimization is four strategies for closing the allocated-vs-utilized gap**: spot/preemptible instances for checkpointable batch work, right-sizing instance type to model size, batching to raise utilization (a worked example cut cost-per-request 4x), and autoscaling to zero for idle-tolerant workloads (a worked example cut monthly cost 83%).
- **Autoscaling a real-time GPU pool to zero needs an SLO-driven decision, not a blind default** — cold-starting a GPU replica can mean a multi-minute weight reload, the same cost Session 10.5's rollback story describes.
- **Token-cost attribution breaks one aggregate bill into per-team, per-feature, or per-customer line items** — an aggregate number can't distinguish a popular, worthwhile feature from a runaway job, and attribution is the prerequisite for both showback and chargeback.
- **An unattributed shared GPU cluster can absorb an unexplained five-figure spike and repeat it the next month** — the real unresolved problem is the missing attribution, not just the one incident.
- **Showback gives visibility with no financial consequence; chargeback actually bills a team's budget** — chargeback drives more behavior change but requires accurate, trusted attribution or it becomes a recurring dispute instead of a fix.
- **A prompt-injection-triggered runaway loop is a FinOps incident as much as a security one** — the fastest catch is per-agent cost attribution with an anomaly threshold, not a monthly bill review.

---

## Quick Check: Fill in the Blanks

1. An idle GPU costs almost exactly what a saturated one costs — unlike a CPU fleet, which __________ its cost down with its load.
2. Token-metered API cost is __________ per request, driven by the actual token count of that specific request.
3. Cloud providers sell spare capacity at a steep discount as __________ instances, which can be reclaimed on short notice.
4. Grouping multiple inference requests into a single forward pass to raise GPU utilization is called __________.
5. Autoscaling a GPU pool to __________ when idle can mean a multi-minute cold-start reload the next time it's needed.
6. __________ breaks one aggregate LLM bill down by team, feature, or customer so it becomes actionable.
7. __________ gives teams visibility into their own cost with no budget impact; __________ actually debits their budget.
8. Chargeback only works if the underlying attribution is accurate and __________, or it becomes a recurring dispute instead of a fix.

**Answers:** 1. autoscales — 2. variable — 3. spot (or preemptible) — 4. batching — 5. zero — 6. Token-cost attribution (or cost attribution) — 7. Showback; chargeback — 8. trusted

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-11/session-11.5-quiz.md`](../../assessments/quizzes/week-11/session-11.5-quiz.md) · Answer key: [`assessments/answer-keys/week-11/session-11.5-quiz-answers.md`](../../assessments/answer-keys/week-11/session-11.5-quiz-answers.md)

Interview-style questions for this topic:

1. *"Why is GPU cost structurally different from typical cloud compute cost — walk through both the idle-GPU problem and the token-metering problem."*
2. *"Name the four GPU cost optimization strategies and explain which workloads each one is and isn't a good fit for."*
3. *"Why isn't watching 'the LLM API bill' as one aggregate number enough to actually manage AI cost?"*
4. *"What's the real difference between showback and chargeback, and what does chargeback require to actually work?"*
5. *"Explain how a prompt-injection incident and a FinOps incident can be the same event, and what infrastructure would catch it fastest."*

---

## Core path — guided activity

**Build a token-cost attribution report.** You'll write a small Python script that takes a raw API usage log (`api_usage_log.json` — individual requests with team, feature, input/output token counts, and timestamps) and a pricing table (`model_pricing.json`), and produces a per-team, per-feature cost breakdown — plus an anomaly flag for any single request or short window whose cost is a clear outlier against that team's own baseline, the exact signal that would have caught Part 4's runaway-loop incident faster than a monthly bill review. Full instructions: [`codebase/exercises/week-11/session-11.5/`](../../codebase/exercises/week-11/session-11.5/).

## Pro path — extended challenge

You'll design a **showback-vs-chargeback rollout plan for a multi-team shared GPU cluster** — which model to start with, what attribution accuracy bar has to be cleared before moving from showback to chargeback, how shared/unattributable costs get allocated, and how disputes get resolved without breaking trust in the whole system. This project is the direct bridge into Session 11.6's cost-attribution dashboard build. Full instructions: [`chapters/session-11-5-finops-for-ai/project/index.html`](../../chapters/session-11-5-finops-for-ai/project/index.html).

## What's next

Session 11.6 — **Week 11 Lab: Mini Build Day** — builds a full cost-attribution dashboard for a multi-team shared GPU cluster, taking this session's attribution and showback/chargeback groundwork the rest of the way to a working tool.
