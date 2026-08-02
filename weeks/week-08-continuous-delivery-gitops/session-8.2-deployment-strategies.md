# Session 8.2: Deployment Strategies

**Week:** 8 — Continuous Delivery & GitOps
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Session 8.1 drew a hard line between CI and CD: CI decides whether an artifact is good; CD decides whether that artifact should be running where it needs to be, safely. This chapter picks up exactly at the moment CD says yes — the artifact is ready, the policy allows it, the deploy window is open. Now what actually happens? Traffic doesn't move from the old version to the new one by magic, and it doesn't move the same way for every kind of service. Rolling, blue-green, and canary are the three answers this session covers, and each one trades off blast radius, infrastructure cost, and rollback speed differently — differently enough that picking the wrong one for a given service isn't a stylistic mistake, it's how a team ends up with users getting contradictory answers mid-conversation, or an unnecessary 2x GPU bill, or a rollout that "watches metrics" without actually watching anything useful.

---

## Part 1: Rolling — Replace in Place, Gradually

### What rolling actually does

A rolling deployment replaces old instances with new ones gradually — one instance or one small batch at a time — until every instance in the fleet is running the new version. This is Kubernetes' default rollout strategy: when you update a Deployment's pod spec, Kubernetes doesn't tear down the whole fleet and stand up a new one; it terminates a few old pods, starts a few new ones in their place, waits for them to become healthy, and repeats until the rollout is complete.

The immediate appeal is resource efficiency: at no point does a rolling deployment need more than the fleet's normal instance count. There's no second environment to provision, no doubled infrastructure bill, no extra capacity to request. That makes it the default most teams reach for without thinking twice, and for a lot of stateless services, that default is exactly right.

<div class="what-is">
<span class="label">What is... a rolling update, mechanically?</span>
Concretely: given a fleet of N instances and a batch size (Kubernetes calls this <code>maxSurge</code>/<code>maxUnavailable</code>), the deployment terminates a batch of old instances, replaces them with new ones, waits for a readiness check to pass, then moves to the next batch. Repeat until every instance is on the new version. No instance sits idle for long, and the total fleet size stays roughly constant throughout — that's the resource-efficiency story. What that mechanical description doesn't show on its own is what's serving traffic <em>during</em> each of those intermediate batches, which is exactly the risk the next section covers.
</div>

### The two real costs

Rolling's efficiency comes with two costs that are easy to gloss over if you only ever think of it as "the default."

First, **rollback is not instant**. If the new version turns out to be broken, reverting to the old version isn't a single flip of a switch — it's another rolling update, this time in reverse, replacing new instances with old ones batch by batch. That takes real time, during which the fleet is *still* a mix of both versions, just now trending the other direction.

Second, and more subtly dangerous: **for every step except the very first and the very last, the fleet has some instances running the old version and some running the new one — and both are serving live traffic at the same time.** For a lot of stateless services, that's genuinely fine — request A hits an old-version instance, request B hits a new-version instance, and neither request depends on the other, so nobody notices. But it's dangerous the moment the two versions aren't fully compatible with each other — a database schema change the old version doesn't understand, or (the case this session cares about most) a model-serving fleet where "old version" and "new version" mean genuinely different answers to the same question.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Rolling deployments replace instances gradually, one batch at a time, with no doubled infrastructure at any point — that's its main appeal.</li>
<li>Rollback is not instant: reverting is another rolling update in reverse, which takes real time.</li>
<li>Every intermediate step has old and new versions serving traffic simultaneously — harmless for most stateless services, dangerous when the two versions aren't compatible.</li>
</ul>
</div>

---

## Part 2: Blue-Green — Two Full Environments, One Instant Switch

### What blue-green actually does

A blue-green deployment takes the opposite approach: instead of gradually replacing instances in one fleet, it runs two complete, parallel environments. "Blue" is whatever's currently serving production traffic. "Green" is a full copy of the fleet running the new version, provisioned and warmed up entirely separately, receiving zero production traffic while it's being validated. When green is ready, traffic switches from blue to green all at once — a load balancer re-point, a DNS cutover, whatever the specific mechanism is — and green becomes the new production.

The appeal here is the mirror image of rolling's: there is no mixed-version window at all. At every moment, either 100% of traffic is on blue or 100% is on green — never a partial mix. And rollback is instant: if green turns out to be broken, switching back to blue is the same kind of all-at-once flip that got you to green in the first place, not a gradual reversal.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">blue-green-phases.txt</span>
</div>
<pre><code>PROVISION:   blue (100% traffic, old version) + green (0% traffic, new version, warming up)
             infra cost: 2x -- both environments fully running

CUTOVER:     blue (100% traffic, old version) + green (0% traffic, new version, warming up)
                    |
                    v  instant switch, all at once
             blue (0% traffic) + green (100% traffic, new version)
             infra cost: still 2x -- blue is kept briefly for instant rollback

TEARDOWN:    blue released, green is now the only environment
             infra cost: back to 1x</code></pre>
</div>

### The real cost: infrastructure doubles

That safety comes at a direct, unavoidable cost: **during the provision and cutover phases, you're running two full production-sized environments at once.** Not briefly, not as a rounding error — the entire time green is being provisioned, warmed up, and validated, and for however long blue is kept around afterward as an instant-rollback safety net, infrastructure cost is roughly double the steady-state number.

For an ordinary stateless web service running on cheap, elastic compute, doubling for a short window is usually an easy trade to make — a few extra containers for an hour is a rounding error on the infrastructure bill. **For a GPU-backed model-serving fleet specifically, that trade is much sharper.** GPUs are expensive per-unit compared to ordinary compute, and per Session 7.5, GPU capacity is often quota-constrained — there may not be a spare fleet's worth of GPUs sitting around to provision on demand at all, and even if there is, doubling GPU spend for the duration of a rollout is a real budget line, not a rounding error. On top of the raw cost, green needs real warm-up time before cutover can even happen: loading multi-gigabyte model weights onto GPU memory and letting caches populate isn't instant, which extends exactly the window where you're paying for two full environments.

<div class="real-world">
<span class="label">Which one is right for a GPU-backed model fleet?</span>
Blue-green's instant rollback and zero mixed-version window sound like exactly what you'd want for a model-serving fleet, given Part 1's warning about mixed-version conversations. But the GPU cost usually rules it out as the default — doubling a quota-constrained, expensive resource for the full provision-and-cutover window is a real constraint, not a preference. This is exactly the gap canary (Part 3) is built to fill: most of blue-green's safety properties, without doubling the fleet.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Blue-green runs two full parallel environments and switches traffic all at once — zero mixed-version window, instant rollback.</li>
<li>Infrastructure cost roughly doubles during the provision and cutover phases, for as long as blue is kept around for rollback safety.</li>
<li>For GPU-backed model serving specifically, that 2x cost is sharper — expensive, often quota-constrained GPUs, plus real warm-up time before cutover can even happen.</li>
</ul>
</div>

---

## Part 3: Canary — Small Slice, Watch, Then Decide

### What canary actually does

A canary deployment routes a small percentage of traffic to the new version — say 5% — while the rest continues to the old version, then watches how the new version behaves before deciding what to do next: advance to a larger percentage, hold steady while investigating, or roll back to 0% if something looks wrong. Traffic increases in stages — 5%, then 25%, then 50%, then 100%, or whatever schedule the team defines — with a real decision point between each stage, not just a timer.

The appeal is the smallest blast radius of the three strategies: if the new version is broken, canary limits how much damage it can do before anyone notices, because only a small slice of traffic was ever exposed to it in the first place. Unlike rolling, a bad canary release doesn't gradually spread until it's caught — it's capped at whatever percentage the rollout had reached. Unlike blue-green, it doesn't require doubling the entire fleet — a canary release can run on a small number of additional instances (or even a small carved-out portion of the existing fleet), not a full second environment.

### The catch: it needs infrastructure, and it needs to actually be watched

Canary's blast-radius advantage doesn't come free. It needs **real traffic-splitting infrastructure** — something has to actually route a specific percentage of requests to the new version and the rest to the old one, which is more machinery than rolling needs (no traffic splitter required) and different machinery than blue-green needs (an all-or-nothing switch, not a percentage split).

More importantly — and this is the part that's easy to skip past when canary is taught as just "gradual traffic shifting" — **canary's entire value depends on the "watch metrics, then decide" step actually being real.** If a team runs a canary rollout but advances on a fixed timer regardless of what's happening, or watches a dashboard that doesn't actually cover the failure mode the new version might introduce, they haven't built a canary deployment. They've built a slower rolling deployment with extra steps and false confidence — all the delay and complexity of staged traffic shifting, with none of the actual safety benefit, because nothing is genuinely deciding whether to advance or roll back.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Canary routes a small, growing percentage of traffic to the new version, watching metrics between stages before advancing.</li>
<li>Smallest blast radius of the three strategies, without doubling the whole fleet the way blue-green does.</li>
<li>It needs real traffic-splitting infrastructure, and critically, it needs metrics genuinely worth trusting — without that, canary is just a slower rolling deployment with extra steps and false confidence.</li>
</ul>
</div>

---

## Part 4: Why This Matters More for AI Infrastructure

Everything above applies to any service, but the trade-offs sharpen specifically for AI-serving infrastructure in three concrete ways.

- **Rolling's mixed-version window is riskier for models than for stateless services.** A typical stateless service's requests are independent of each other, so serving request A on the old version and request B on the new version rarely produces a visible contradiction. A model conversation is not independent turn-to-turn — the model's earlier response is part of the context for what comes next. If a rolling deployment routes a user's first message to an old-model instance and their follow-up to a new-model instance, the same conversation can get answers that visibly conflict with each other, in a way a user will actually notice and be confused by.
- **Blue-green's cost problem is sharper for GPU-backed serving**, as Part 2 already covered: doubling GPU allocation, even briefly, is expensive and often quota-constrained, and comes with real model-loading warm-up time on top of the raw cost.
- **Canary is the natural fit for model rollouts** — it avoids blue-green's doubled GPU cost while still bounding a bad model version's blast radius to a small slice of traffic, catching a quality regression before it reaches everyone rather than after. This session only previews that fit; Session 8.5's progressive delivery builds the actual mechanics of a proper model canary rollout — automated promotion based on real evaluation metrics, not just a fixed traffic-percentage schedule.

<div class="real-world">
<span class="label">The Conversation That Argued With Itself</span>
A platform team ships a new version of their model-serving fleet using a standard rolling deployment across 12 GPU instances — the same strategy that's always worked fine for their stateless API layer. Partway through the rollout, with roughly half the fleet on the new model and half still on the old one, support tickets start coming in: users report that a multi-turn conversation will answer a question one way, then a follow-up question in the same session gets a response that flatly contradicts the first answer, as if the assistant forgot what it just said. Nothing crashed, no error was logged, no health check failed — every individual instance was working exactly as designed. The problem was invisible to every signal the team was watching, because the rolling deployment was never built to guarantee a single conversation stays pinned to one model version, and the load balancer had no reason to know that mattered. By the time someone connects the pattern to the in-progress rollout, dozens of sessions have already gotten contradictory answers. The fix isn't "stop using rolling deployments" — it's recognizing that a strategy that's perfectly safe for a stateless API is the wrong default for a stateful conversation experience, and that this is exactly the kind of call this session's trade-offs are for.
</div>

<details>
<summary>Go Deeper: is there a way to make rolling safer for stateful services without switching strategies entirely?</summary>
<p>
Sometimes. If the routing layer can pin a given session (or user, or conversation ID) to a consistent backend for the duration of that session — a technique often called session affinity or sticky routing — a rolling deployment can avoid mid-conversation version-switching even while different sessions are on different versions simultaneously. That narrows the blast radius from "any request might hit either version" down to "a session starts on whichever version was live when it began, and stays there" — which doesn't eliminate the mixed-fleet window, but does eliminate the specific failure mode of a single conversation getting contradictory answers from two different versions. It's a partial mitigation, not a substitute for choosing a strategy — and it doesn't help at all with rolling's other cost, that rollback still isn't instant.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Rolling's mixed-version window is more dangerous for models than for stateless services, because a single conversation's turns aren't independent of each other the way separate stateless requests are.</li>
<li>Blue-green's doubled-infrastructure cost is sharper for GPU-backed model serving specifically — expensive, quota-constrained GPUs, plus real warm-up time.</li>
<li>Canary is the natural fit for model rollouts, bounding blast radius without doubling the GPU fleet — previewed here, built properly in Session 8.5's progressive delivery.</li>
</ul>
</div>

---

## Points to Remember

- **Rolling replaces instances gradually with no doubled infrastructure**, but rollback isn't instant and every intermediate step has old and new versions serving traffic simultaneously.
- **That mixed-version window is dangerous specifically when the two versions aren't compatible** — a schema change, or (for models) inconsistent behavior across the same conversation.
- **Blue-green runs two full parallel environments and switches all at once** — zero mixed-version window, instant rollback, but roughly double infrastructure cost during the provision and cutover phases.
- **Blue-green's 2x cost is much sharper for GPU-backed model serving** — expensive, often quota-constrained GPUs, plus real model-warm-up time before cutover.
- **Canary routes a small, growing percentage of traffic to the new version and watches metrics before advancing** — smallest blast radius of the three, without doubling the whole fleet.
- **Canary needs real traffic-splitting infrastructure and, critically, metrics actually worth trusting** — without a genuine "watch and decide" step, it's just a slower rolling deployment with extra steps and false confidence.
- **Rolling is riskier for models than for stateless services** because a conversation's turns aren't independent; **canary is the natural fit for model rollouts**, previewed here and built properly in Session 8.5.

---

## Quick Check: Fill in the Blanks

1. A rolling deployment replaces instances __________ — one batch at a time — rather than all at once.
2. The core risk of a rolling deployment is a window where __________ and __________ versions are both serving traffic simultaneously.
3. A __________ deployment runs two full parallel environments and switches all traffic at once.
4. Blue-green's infrastructure cost roughly __________ during the provision and cutover phases.
5. A __________ deployment routes a small, growing percentage of traffic to the new version, watching metrics before advancing.
6. Without a genuine "watch and decide" step between stages, a canary deployment is just a slower __________ deployment with extra steps and false confidence.

**Answers:** 1. gradually — 2. old, new — 3. blue-green — 4. doubles — 5. canary — 6. rolling

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-08/session-8.2-quiz.md`](../../assessments/quizzes/week-08/session-8.2-quiz.md) · Answer key: [`assessments/answer-keys/week-08/session-8.2-quiz-answers.md`](../../assessments/answer-keys/week-08/session-8.2-quiz-answers.md)

Interview-style questions for this topic:

1. *"Compare rolling, blue-green, and canary deployments on three dimensions: blast radius, infrastructure cost, and rollback speed."*
2. *"Why is blue-green's infrastructure cost a bigger deal for a GPU-backed model-serving fleet than for a typical stateless web service?"*
3. *"What does a canary deployment actually require to be safe, beyond just splitting traffic by percentage? What happens if that requirement isn't met?"*
4. *"A team's rolling deployment of a model-serving fleet causes users to get contradictory answers mid-conversation. What went wrong, and why doesn't this same failure mode usually show up for a stateless web service using the same strategy?"*
5. *"If you had to pick a default deployment strategy for a new GPU-backed model-serving service with no other information, which would you pick and why?"*

---

## Core path — guided activity

**Build a deployment strategy simulator.** You'll write a small Python script that, given a strategy (`rolling`, `blue-green`, or `canary`), a fleet size, and a step count, simulates and prints the instance-state or traffic-split at every step — old/new instance lists for rolling, the three fixed phases and their infrastructure-cost multiplier for blue-green, and the quadratic traffic-percentage ramp for canary. Full instructions: [`codebase/exercises/week-08/session-8.2/`](../../codebase/exercises/week-08/session-8.2/).

## Pro path — extended challenge

You'll design a **deployment strategy assignment across a set of real services with different risk, cost, and consistency profiles** — including at least one GPU-backed model-serving case — deciding which of rolling, blue-green, or canary fits each one and justifying the choice against this session's actual trade-offs, not just picking the strategy that sounds safest in the abstract. Full instructions: [`chapters/session-8-2-deployment-strategies/project/index.html`](../../chapters/session-8-2-deployment-strategies/project/index.html).

## What's next

Session 8.3 — **GitOps Principles** — takes the deployment-strategy question this session answered and asks how the *desired state* driving any of these rollouts should actually be declared and enforced: not by someone running `kubectl apply` by hand, but by a Git repository that's the single source of truth for what's supposed to be running, with an automated process that continuously reconciles reality against it.
