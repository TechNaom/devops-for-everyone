# Session 13.2: Real-World Case Study Day I

**Week:** 13 — Capstone, Case Studies & Career Prep
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Every week of this program has taught a concept and then shown it breaking in a specific, worked incident — a deliberate choice, because production infrastructure doesn't fail in generic ways, it fails in the exact particular way a specific team's specific shortcut set it up to fail. This session and Session 13.4 step back from teaching new concepts and do something slightly different: read a case study cold, the way you'd encounter one in a postmortem review or a systems-design interview, and extract the reusable lesson yourself instead of having it handed to you paragraph by paragraph. This is also the session where the case study earns its keep for your own capstone — `halcyon-retail`'s incident below is chosen specifically because it's a failure mode `corvus-desk`'s own Build Day (Session 13.3) has to design around from the first line of its autoscaling policy, not an unrelated story.

---

## Part 1: How to Read a Case Study Like an Interviewer Would

### What a case study is actually testing

A case study isn't testing whether you can recite what went wrong — it's testing whether you can separate a **symptom** (what a user or dashboard saw) from a **root cause** (the actual mechanical reason it happened) from a **contributing factor** (something that made the incident worse or slower to resolve, without being the root cause itself). Conflating these three is the single most common mistake in both real postmortems and interview answers about them: "the service went down because of high traffic" names a symptom's trigger, not a root cause — plenty of services handle high traffic fine, so the real question is always *why this particular system couldn't*.

**Core path**: for this session, that means reading `halcyon-retail`'s incident below and being able to state its symptom, root cause, and contributing factors as three separate, distinct sentences. **Pro path**: it means being able to say what *specific, checkable* change would have prevented it — not "better monitoring" in the abstract, but the actual metric, the actual alert threshold, the actual policy that was missing.

<div class="what-is">
<span class="label">What is... a root cause, precisely (and what it isn't)?</span>
A root cause is the mechanical reason a system's actual behavior diverged from its intended behavior — not the trigger that exposed it. "Traffic spiked" is a trigger; "the autoscaler was scaling on a metric that didn't reflect the resource that was actually exhausted" is a root cause. A useful test: if you removed the trigger but left the root cause in place, would the system still be one incident away from the same failure? If yes, you've found the root cause. If the system would be fine as long as that one trigger never recurs, you've only found a trigger — the real root cause is still hiding underneath it.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A case study tests whether you can separate symptom, root cause, and contributing factor — not whether you can recite what happened.</li>
<li>A root cause is the mechanical reason behavior diverged from intent, not the trigger that exposed it — test it by asking "would this still be one incident away from failing if the trigger never recurred?"</li>
<li>Core path: name the symptom, root cause, and contributing factors as three distinct sentences. Pro path: name the specific, checkable change that would have prevented it.</li>
</ul>
</div>

---

## Part 2: Case Study — halcyon-retail's Flash-Sale Autoscaling Failure

### The company and the setup

`halcyon-retail` is a mid-size e-commerce company running a product-recommendation service — an LLM-backed system that generates personalized "you might also like" suggestions at checkout, served from a GPU-backed inference cluster behind a Horizontal Pod Autoscaler (HPA). The HPA was configured, as most teams' first GPU-serving HPA is, to scale on **CPU utilization** — the default metric, the one every Kubernetes tutorial reaches for first, and the one that had worked fine for every CPU-bound service `halcyon-retail` had shipped before this one.

### The incident

On **November 18, 2025**, `halcyon-retail` ran a scheduled flash sale. Traffic to the checkout page — and therefore to the recommendation service — began climbing at 10:58 AM as the sale opened, roughly 6x baseline within 12 minutes. CPU utilization on the inference pods stayed comfortably under the HPA's 70% scale-up threshold throughout, because the actual bottleneck wasn't CPU at all: each pod's GPU was running a batch of concurrent inference requests, and **GPU memory** — the KV-cache footprint of all those concurrent requests — was the resource actually filling up. The HPA, watching a metric that had nothing to do with the real constraint, never triggered a scale-out. At 11:14 AM, the first pod's GPU memory was exhausted; it OOM-crashed, its requests failed over to the remaining pods, which pushed *their* GPU memory over the edge in turn — a cascading crash-loop across the whole inference deployment. **The outage lasted 92 minutes**, during peak flash-sale traffic, and **roughly 340,000 recommendation requests failed**, falling back to a generic (and far lower-converting) recommendation list for the remainder of the sale.

<div class="real-world">
<span class="label">Why this wasn't "just high traffic"</span>
halcyon-retail's platform team had handled bigger CPU-bound traffic spikes before without incident — the HPA scaling on CPU had worked every time. The flash sale wasn't unusual in traffic volume; it was unusual in what actually became the bottleneck. That's the whole lesson of this case study, and it's why "traffic spiked" is a trigger, not a root cause: the same spike against a GPU-memory-aware autoscaling policy would very likely have scaled out cleanly, the same way every previous CPU-bound spike had.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>halcyon-retail's recommendation service autoscaled on CPU utilization — the default, tutorial-standard metric — while its actual constraint under load was GPU memory (KV-cache footprint).</li>
<li>On Nov 18, 2025, a flash sale drove a 6x traffic spike in 12 minutes; CPU stayed under the HPA's threshold the whole time, so no scale-out ever triggered.</li>
<li>The outage lasted 92 minutes and cost roughly 340,000 failed recommendation requests, cascading from one pod's GPU OOM into a crash-loop across the deployment.</li>
</ul>
</div>

---

## Part 3: Naming the Root Cause, Not Just the Symptom

### Separating the three layers

**Symptom**: recommendation requests started failing at 11:14 AM, cascading across the deployment, visible on dashboards as a spike in 5xx errors and a collapse in served-recommendation rate.

**Root cause**: the HPA's scaling metric (CPU utilization) did not reflect the resource that actually became scarce under this workload's real bottleneck (GPU memory / KV-cache capacity). This is a **metric-resource mismatch** — the autoscaler was working exactly as configured, and the configuration was wrong for what the service actually needed to watch.

**Contributing factors**, each of which made the incident worse without being the root cause itself:
- **No pre-warmed capacity buffer** for a scheduled, known-in-advance traffic event — the team knew the flash sale's start time and could have pre-scaled ahead of it, but had no process for doing so.
- **No GPU-memory alert at all**, at any threshold — so even a human noticing the trend and manually intervening wasn't possible; nobody had visibility into the metric that was actually running out.
- **Failover-to-generic-recommendations existed but degraded conversion silently** — the fallback prevented a total outage but nobody had instrumented how much revenue the fallback was costing per minute, which slowed the incident's prioritization internally.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">halcyon-retail-incident-timeline.txt</span>
</div>
<pre><code>10:58 AM  flash sale opens -- traffic begins climbing (6x baseline by 11:10)
11:10 AM  CPU utilization: 41% (well under 70% HPA scale-up threshold)
          GPU memory:      94% and climbing (not monitored, no alert)
11:14 AM  pod 1 GPU OOM -- crashes, requests fail over to remaining pods
11:14-11:22 cascading OOM crash-loop across the deployment
11:22 AM  fallback to generic recommendations kicks in (partial mitigation)
12:46 PM  GPU-memory-aware manual scale-out completes, service fully recovers
          -----
          total outage duration:        92 minutes
          failed recommendation requests: ~340,000
          root cause: HPA scaled on CPU; real bottleneck was GPU memory</code></pre>
</div>

<details class="go-deeper">
<summary>Go Deeper: why didn't scaling on GPU utilization (not memory) fix this?</summary>
<p>
It's a natural next guess, and it's still not quite right — GPU utilization (compute busy-ness) and GPU memory (KV-cache footprint) are different resources that can diverge sharply under LLM inference specifically. A batch of concurrent requests can push GPU memory toward its ceiling well before compute utilization looks saturated, because each additional concurrent request adds another KV-cache allocation regardless of how "busy" the GPU's compute units are at that moment. This is exactly the AI-specific wrinkle Session 6.4's model-serving-patterns material and Session 10.4's AI-observability material both flagged: generic infrastructure metrics (CPU, even raw GPU utilization) don't automatically capture what breaks an LLM-serving workload first. The metric that actually reflects the real constraint here is GPU memory utilization or, more precisely, current KV-cache occupancy relative to capacity — and that's what halcyon-retail's fix (Part 4) switches to.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Symptom: cascading 5xx errors and a collapse in served recommendations starting at 11:14 AM. Root cause: a metric-resource mismatch — the HPA scaled on CPU while the real constraint was GPU memory.</li>
<li>Contributing factors: no pre-warmed capacity for a known-in-advance sale, no GPU-memory alerting at any threshold, and no visibility into the fallback's revenue cost that would have sped up prioritization.</li>
<li>GPU utilization and GPU memory are different resources under LLM inference specifically — a workload can exhaust memory (KV-cache) well before compute utilization looks saturated.</li>
</ul>
</div>

---

## Part 4: The Fix, and What It Generalizes To

### What halcyon-retail actually changed

`halcyon-retail`'s platform team made three changes, each targeting one layer of Part 3's analysis directly:

1. **Switched the HPA's scaling signal** from CPU utilization to a custom-metrics adapter exposing GPU memory utilization (percentage of KV-cache capacity in use), scraped from the inference server's own metrics endpoint — matching the resource that actually constrains this workload, not the one that's easiest to read by default.
2. **Added a pre-warm step to the deployment pipeline** for any scheduled, known-in-advance traffic event: a manual (later automated) pre-scale to a higher baseline pod count starting 15 minutes before a flash sale's announced start time.
3. **Added a GPU-memory alert** at 80% utilization — well before the 94%-and-climbing level that preceded the actual OOM — routed to the on-call rotation, so a human has a window to intervene even if the autoscaler itself is misbehaving.

Six weeks later, a second flash sale drove a comparable traffic spike. The pre-warm step had already scaled the deployment ahead of the sale's start; GPU memory peaked at 71% and the new HPA metric triggered one additional scale-out at the 65% mark, with zero failed requests and zero pages.

### Why this is exactly corvus-desk's problem too

This case study isn't a detour from this week's capstone thread — it's the reason Session 13.3's Build Day treats autoscaling policy as a first-class design decision rather than a Kubernetes default left untouched. `corvus-desk` serves an LLM-backed retrieval-and-generation workload behind an HPA, the same shape as halcyon-retail's recommendation service, and the same metric-resource mismatch is available to make by default if nobody deliberately chooses otherwise. **Pro path**: when you build `corvus-desk`'s M1 milestone in Session 13.3, decide explicitly what metric its own autoscaler watches, and be ready to justify why — "the default" is not a justification, it's the exact decision that cost halcyon-retail 92 minutes and 340,000 requests.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>The fix: scale on GPU memory utilization (not CPU), pre-warm capacity ahead of known traffic events, and alert on GPU memory at 80% — well before the level that preceded the original OOM.</li>
<li>A second flash sale six weeks later, with the fix in place, produced zero failed requests and zero pages under a comparable traffic spike.</li>
<li>corvus-desk's own Build Day (Session 13.3) has to make an explicit, justified autoscaling-metric choice for exactly this reason — "the default" is the decision that caused this incident, not a neutral one.</li>
</ul>
</div>

---

## Points to Remember

- **A case study tests symptom/root-cause/contributing-factor separation** — "traffic spiked" is a trigger, not a root cause; the real question is always why this particular system couldn't handle it.
- **halcyon-retail's root cause**: a metric-resource mismatch — its HPA scaled on CPU utilization while the real constraint under LLM-inference load was GPU memory (KV-cache footprint).
- **The incident's numbers**: Nov 18, 2025, a 6x traffic spike in 12 minutes, a 92-minute outage, roughly 340,000 failed recommendation requests.
- **Three contributing factors**: no pre-warmed capacity for a known-in-advance event, no GPU-memory alerting at any threshold, and no visibility into the fallback's revenue cost.
- **GPU utilization and GPU memory are different resources under LLM inference** — a workload's memory (KV-cache) can exhaust well before compute utilization looks saturated.
- **The fix (GPU-memory-based autoscaling, pre-warming, an 80% alert threshold) held up under a comparable second spike six weeks later**, with zero failed requests.
- **This case study is a direct design input to corvus-desk's own Build Day** — its autoscaling metric has to be an explicit, justified choice, not a default left untouched.

---

## Quick Check: Fill in the Blanks

1. A useful root-cause test asks: would the system still be one incident away from failure if the __________ never recurred?
2. halcyon-retail's HPA scaled on CPU utilization while the real constraint under load was __________.
3. The flash sale drove a __________x traffic spike within 12 minutes.
4. The outage lasted __________ minutes and cost roughly __________ failed recommendation requests.
5. The fix added a GPU-memory alert at __________% utilization, well before the level that preceded the actual OOM.
6. The pre-warm step scales the deployment ahead of a known event's start by __________ minutes.
7. Six weeks after the fix, a second comparable spike produced __________ failed requests.

**Answers:** 1. trigger — 2. GPU memory (KV-cache footprint) — 3. 6 — 4. 92; 340,000 — 5. 80 — 6. 15 — 7. zero (0)

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-13/session-13.2-quiz.md`](../../assessments/quizzes/week-13/session-13.2-quiz.md) · Answer key: [`assessments/answer-keys/week-13/session-13.2-quiz-answers.md`](../../assessments/answer-keys/week-13/session-13.2-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk through how you'd separate a symptom from a root cause when reading an incident case study."*
2. *"Explain halcyon-retail's incident: what actually broke, and why did the autoscaler not catch it?"*
3. *"Why are GPU utilization and GPU memory different resources for an LLM-serving workload, and why does that matter for autoscaling?"*
4. *"Design the autoscaling policy you'd use for a GPU-backed inference service, and justify the metric you'd scale on."*
5. *"What contributing factors made halcyon-retail's incident worse, separate from the root cause itself?"*

---

## Core path — guided activity

**Build an incident root-cause classifier.** You'll write a small Python script that takes a set of incident-timeline events and metric readings and classifies each contributing statement as symptom, root cause, or contributing factor, then checks whether the declared root cause passes the "would it still fail without the trigger" test. Full instructions: [`codebase/exercises/week-13/session-13.2/`](../../codebase/exercises/week-13/session-13.2/).

## Pro path — extended challenge

You'll design **corvus-desk's own autoscaling and pre-warming policy**, using halcyon-retail's incident as the constraint to design around: which metric to scale on, what alert thresholds to set, and whether/when to pre-warm capacity — defended with the same rigor halcyon-retail's platform team had to apply after the fact. Full instructions: [`chapters/session-13-2-real-world-case-study-day-i/project/index.html`](../../chapters/session-13-2-real-world-case-study-day-i/project/index.html).

## What's next

Session 13.3 — **Capstone Build Day I** — is where corvus-desk's M1 and M2 milestones actually get built, including the autoscaling policy this session's case study makes a first-class design decision rather than a default left untouched.
