# Session 12.5: Model Retirement & Deprecation

**Week:** 12 — MLOps/LLMOps Deep Dive
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Session 12.1 drew the model lifecycle as six real stages — experiment, candidate, staging, production, deprecated, retired — and spent almost its entire time on the first four, because that's where the exciting failures live: a champion with no registry entry, a rollback that takes six hours instead of four minutes. This chapter is the other end of that same lifecycle, and it's the unglamorous half on purpose. Nobody gets paged in the middle of the night to celebrate a model retirement going well. But everything Weeks 12.1 through 12.4 built — a registry, RAG and agent infrastructure sitting on top of a model, a fine-tuning pipeline that produces new candidates, an eval gate that promotes them — eventually produces a model that needs to come *down*, and "retire the model" gets treated, constantly, as a synonym for "stop actively working on it" instead of what it actually is: its own managed process, with its own timeline, its own audit step, and its own way of going quietly, expensively wrong. This chapter's worked example is about exactly that — a company that thought it retired a model, and was wrong about it for eleven days.

---

## Part 1: Retirement Is a Real Process, Not "Stop Working On It"

### The lifecycle doesn't end at "production"

Session 12.1 was explicit that the model lifecycle has two stages past "production champion": **deprecated** — superseded, kept around deliberately for a rollback window or because some consumer hasn't migrated yet — and **retired** — no longer served anywhere, and no longer expected to be. The gap most teams fall into is treating "deprecated" as an announcement and "retired" as whatever naturally happens afterward, rather than as two states each requiring its own explicit, checkable transition — the exact same principle Session 12.1 applied to promotion, just run in reverse. Promotion into production requires a registry entry, a linked training run, a passing eval gate. Retirement requires its own equivalent list, and most teams don't have one, because retiring a model doesn't feel like it needs infrastructure the way shipping one does.

<div class="what-is">
<span class="label">What is... the difference between "deprecated" and "retired," precisely?</span>
A model is <strong>deprecated</strong> when it has been superseded by a new champion but is still deliberately reachable — for a rollback window, for auditability, or because a known consumer hasn't migrated yet. A model is <strong>retired</strong> when it is no longer served anywhere and no longer expected to be, which is a claim about infrastructure, not intent. The transition from deprecated to retired should require the same kind of explicit, verified gate that promotion to production requires — not just "enough time has passed since we deprecated it." Part 4 of this chapter builds that gate in full.
</div>

### Why this is the mirror image of promotion, not its opposite

Promotion and retirement look like opposite operations — one adds traffic to a model, the other removes it — but they share the exact same structural requirement: a specific, checkable condition has to be met before the transition counts as done, and "someone believes it's done" is not that condition. A candidate becomes a production champion when it passes an eval gate *and* someone with authority signs off — not when it "seemed fine in staging." A deprecated model becomes retired when its serving capacity is *verified* torn down *and* every known consumer has migrated — not when the announced sunset date has simply come and gone. Treating retirement as the informal, low-effort mirror of promotion's rigor is exactly backwards: a bad promotion ships a model that isn't ready. A bad retirement removes a model that other systems are still quietly depending on.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>The model lifecycle doesn't end at "production" — deprecated and retired are two distinct states, each requiring its own explicit, checkable transition, not an announcement followed by whatever happens next.</li>
<li>Deprecated means superseded but deliberately still reachable; retired means no longer served anywhere and verified as such — a claim about infrastructure, not a claim about intent or elapsed time.</li>
<li>Retirement is the mirror image of promotion, not its informal opposite — it needs the same rigor (an explicit, verified gate), because a bad retirement doesn't fail to ship something new, it removes something other systems may still depend on.</li>
</ul>
</div>

---

## Part 2: The Dependency-Audit-Before-Announcing Discipline

### You can't know who's safe to notify if you don't know who's calling

The single decision that determines whether a retirement goes well or badly happens before any shutdown date is ever announced: does the team actually know, from evidence, who calls this model — or does it know from memory? A platform team's mental model of "who depends on this" is built from Slack threads, onboarding conversations, and whoever happened to ask for API access directly. That mental model is real information, but it is not an audit, and the two are trivially easy to mistake for each other because most of the time, for most models, they happen to agree. The failure mode only shows up on the model where they don't — and there's no way to tell which model that is in advance without actually running the audit.

A real **dependency audit** means querying access logs, call graphs, or a model registry's own consumer-tracking (Session 12.1's registry is exactly the source of truth this audit should query) for every service that has actually called the model recently — not asking around, not checking who filed a ticket for API access, not relying on an architecture diagram that hasn't been updated in a year. The output is a list of real consumers, each with real, timestamped evidence they called this model — not a list of who the platform team remembers granting access to.

<div class="what-is">
<span class="label">What is... the difference between a "known consumer" and an "audited consumer," precisely?</span>
A <strong>known consumer</strong> is any service the platform team believes calls a given model, based on institutional memory: who asked for access, who's mentioned in a design doc, who was in the room when the model shipped. An <strong>audited consumer</strong> is any service that access logs or a registry's call-tracking actually show calling the model, within some recent window, with a timestamp as evidence. The two lists overlap heavily in a healthy organization — but "known" is a claim about what people remember, and "audited" is a claim about what actually happened. A deprecation notice that only reaches known consumers is, by construction, blind to the gap between the two lists, and that gap is exactly where Part 3's incident lives.
</div>

### Ordering matters: audit first, announce second

The natural instinct is to announce a shutdown date and use the notice period itself to "figure out who's affected" — teams surface themselves when they see the announcement, the thinking goes, so the audit and the notice period can run in parallel. This ordering has a structural flaw: it only reaches consumers who are watching the channel the announcement went out on, or who happen to notice their own dependency before the shutdown date arrives. A consumer nobody on the platform team knew about is, by definition, not going to self-identify from an announcement they never saw or had no reason to connect to their own system. Running the audit *before* announcing a date means the announcement itself can be targeted — sent directly to every real consumer team the audit surfaced, not broadcast generally and hoped for.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A platform team's mental model of "who depends on this" is built from memory — Slack, onboarding conversations, who asked for access — and it is not the same thing as an audit, even though the two usually agree.</li>
<li>A real dependency audit queries access logs, call graphs, or a registry's consumer-tracking for evidence of who actually called the model recently — not who people remember granting access to.</li>
<li>The audit has to run before a shutdown date is announced, not in parallel with the notice period — an announcement can only reach consumers who see it, and a consumer nobody knew about won't self-identify from a notice they never had reason to connect to their own system.</li>
</ul>
</div>

---

## Part 3: The Failure Mode — vertex-analytics's Two-Part Incident

### Setting the stage

`vertex-analytics`, a company running pricing models for internal and external consumers, has `pricing-model-v3` in production, performing well, for months. The platform team decides it's time to retire `pricing-model-v2`, the model it replaced. They announce internally in a Slack message, set a shutdown date two weeks out, and decommission the serving endpoint on schedule. What they don't do — the single missing step this entire incident traces back to — is run an actual dependency audit to find every real consumer of `pricing-model-v2`'s endpoint before setting that date.

<div class="real-world">
<span class="label">vertex-analytics: the retirement that wasn't, twice</span>
Three days after the announced shutdown, an internal executive dashboard, <code>revenue-forecast-dashboard</code>, owned by a completely different team that never saw the Slack message, starts throwing errors on every page load. It calls <code>pricing-model-v2</code>'s endpoint directly for a "current pricing" widget that nobody on either team remembered was wired to it — the owning team didn't know the dependency existed until it broke in front of executives. Tracing the outage back to a model everyone believed was already retired takes <strong>3 hours and 20 minutes</strong>.<br><br>
That's the first half. The second half is worse, and nobody notices it for over a week and a half: the "decommission" the platform team performed on schedule stopped active development on <code>pricing-model-v2</code>, but never actually tore down the load balancer target group behind its serving endpoint. For <strong>11 days after the announced shutdown date</strong>, the endpoint keeps receiving and successfully serving traffic from a legacy internal batch job with a stale, unmonitored retry-and-fallback wrapper — roughly <strong>400 requests a day</strong>, <strong>4,400 requests total</strong>, to a model everyone in the company believed no longer existed. Nobody notices until someone doing unrelated infrastructure cleanup finds the target group still has healthy backends attached.<br><br>
The dependency audit that finally runs, after the incident, finds <strong>4 total consumers</strong> of <code>pricing-model-v2</code>. The platform team, going in, had only been aware of <strong>2</strong>.
</div>

### Naming the specific failure modes, not just the outcome

Two distinct things went wrong, and they are not the same mistake wearing different clothes: **the surprise dependency** — `revenue-forecast-dashboard` — is a failure of the audit step. Nobody ran the query that would have surfaced it before announcing a date, so a real, active consumer got zero notice and found out its dependency was gone the same way its executive users did: by watching it break. **The zombie traffic** — the legacy batch job — is a failure of the decommission step, and it's the more insidious of the two, because it produces no visible symptom at all. The batch job's retry-and-fallback wrapper was built to tolerate the endpoint being flaky, not to notice the endpoint being *gone*, and since the endpoint wasn't actually gone — just no longer developed — every one of its 4,400 requests over 11 days succeeded. "Retired on paper" and "retired in reality" were two different claims, and only one of them was ever actually checked.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>vertex-analytics announced pricing-model-v2's retirement via Slack, two weeks' notice, with no dependency audit run beforehand — only 2 of the model's 4 real consumers were known going in.</li>
<li>revenue-forecast-dashboard, an unknown consumer, broke 3 days after shutdown and took 3 hours 20 minutes to trace back — a failure of the audit-before-announcing step.</li>
<li>A legacy batch job kept successfully calling the "retired" endpoint for 11 days post-shutdown, ~400 requests/day, 4,400 requests total — a failure of the decommission-verification step, because the load balancer target group was never actually torn down, only its active development was stopped.</li>
</ul>
</div>

---

## Part 4: Designing a Real Deprecation Process

### The five pieces vertex-analytics's fix actually needed

Fixing what went wrong for `pricing-model-v2` generalizes into a process any team can run for its next retirement, and every piece maps directly onto one of the two failures in Part 3:

**A documented deprecation notice period — minimum 30 days — announced through a channel consumers are actually required to watch.** A Slack message is not a notice; it's a note to whoever happens to be in that channel that week. A service catalog entry, a deprecation ticket filed directly against every known consumer team, or an automated deprecation warning header on the model's own API responses all reach people a Slack post structurally cannot.

**A dependency audit run before announcing a shutdown date, not after.** Part 2 already made this case in full — querying real access logs and call graphs, not team memory, is the only way the announcement can be targeted at every actual consumer instead of just the ones the platform team happened to remember.

**A migration target and a hard cutover plan communicated to every identified consumer.** Every consumer the audit surfaces needs to know not just that the old model is going away, but specifically what to call instead and by when — the same graceful-cutover discipline Session 8.2 taught for blue-green and canary deployments, just applied to the *removal* of a serving target instead of the introduction of a new one.

**An actual decommission step that removes serving capacity — verified after the fact, not assumed.** This is the fix for the zombie-traffic half of the incident specifically: "retired" cannot be allowed to silently mean "still technically reachable." Verification means confirming the load balancer target group has no healthy backends and the endpoint returns nothing when called, checked explicitly after the sunset date — not inferred from the fact that nobody's actively developing it anymore.

**A documented data retention/deletion policy for the retired model's artifacts, training data, and logs.** Tearing down serving capacity and deleting the underlying data are two different actions on two different timelines, and conflating them is its own mistake in the other direction: a model's training data or prediction logs may carry a regulatory retention requirement (ties directly to Week 11's compliance concerns) that has nothing to do with whether the model is still serving traffic. A real deprecation checklist treats "can we delete this" as a separate, explicit question from "have we stopped serving this."

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">real-deprecation-checklist.txt</span>
</div>
<pre><code>BEFORE announcing a shutdown date:
  [ ] Run a real dependency audit -- access logs / call graphs / registry
      consumer tracking. NOT team memory, NOT who asked for API access.

AT announcement time:
  [ ] Minimum 30-day notice period
  [ ] Announced through a channel consumers are REQUIRED to watch --
      service catalog entry, deprecation ticket per known consumer,
      automated API warning header. Not Slack alone.
  [ ] Migration target + hard cutover plan sent to every audited consumer

AT the sunset date:
  [ ] Decommission = actually remove serving capacity
  [ ] VERIFY: load balancer target group has zero healthy backends
  [ ] VERIFY: calling the endpoint returns nothing, checked explicitly
      -- not assumed from "nobody's developing it anymore"

SEPARATELY, on its own timeline:
  [ ] Documented data retention/deletion policy for artifacts,
      training data, and logs -- driven by compliance requirements,
      NOT by the decommission date</code></pre>
</div>

<details class="go-deeper">
<summary>Go Deeper: if the endpoint is decommissioned and verified, why keep a retention policy at all — why not just delete everything?</summary>
<p>
Because the serving endpoint and the data it produced or trained on are governed by different obligations, and treating "we retired the model" as license to delete everything conflates them. A model's training data may be subject to a regulatory retention requirement — financial services and healthcare both commonly carry multi-year retention rules on decision-influencing data — that exists independent of whether the model that used it is still running. Prediction logs may be needed for an audit, a bias investigation, or a legal hold that has nothing to do with the model's current lifecycle stage. A team that defaults to "retired means deleted" risks destroying records a compliance obligation required them to keep, which is a different and in some ways worse failure than the zombie-traffic incident this chapter's story is built around — that incident was embarrassing and cost hours; deleting data under an active retention requirement can cost a great deal more. The fix is treating "stop serving" and "when can we delete this" as two separate checklist items with two separate owners, not one combined decision made at retirement time.
</p>
</details>

### How this connects to the rest of Week 12 and beyond

This session closes the loop Session 12.1 opened: production, deprecated, retired — and the registry that session introduced is exactly the source of truth a real dependency audit should query, not a separate system built from scratch for this purpose. Everything Sessions 12.2 through 12.4 added — RAG and agent infrastructure sitting on top of a model, a fine-tuning pipeline producing new candidates, an eval gate promoting them — eventually produces something that needs to retire the same way `pricing-model-v2` did, and the same two failure points (audit before announcing, verified decommission) apply regardless of what's calling the model or how it got promoted. Session 8.2's blue-green and canary deployment discipline is the same graceful-cutover principle this chapter applies in reverse: a deployment strategy manages traffic moving *toward* a new target carefully; a real deprecation process manages traffic moving *away from* an old one with the same care, not a hard stop. And the dashboard outage in Part 3 is a real incident with a real postmortem — the same blameless, mechanism-focused discipline Session 10.5 built out for incident response, and that Session 1.5 introduced from the very start of this course, applies exactly as much to "we retired a model wrong" as it does to any other outage.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A real deprecation process has five pieces: a minimum notice period through a channel consumers are required to watch, a pre-announcement dependency audit, a communicated migration target and cutover plan, a verified (not assumed) decommission, and a data retention/deletion policy tracked separately from the decommission itself.</li>
<li>Verified decommission specifically means checking that serving capacity is actually gone — zero healthy backends, an endpoint that returns nothing — not inferring it from the fact that nobody's actively developing the model anymore.</li>
<li>Data retention and serving decommission run on separate timelines governed by separate obligations — treating "retired" as license to delete everything risks destroying records a compliance requirement obligated the team to keep.</li>
</ul>
</div>

---

## Points to Remember

- **Retirement is its own managed process with its own timeline** — not a synonym for "stop actively working on it," and the same rigor promotion requires (Session 12.1) applies in reverse.
- **Deprecated and retired are distinct, verified states** — deprecated means superseded but deliberately still reachable; retired means no longer served anywhere, confirmed, not assumed.
- **A dependency audit has to run before a shutdown date is announced, not during the notice period** — an announcement can only reach consumers who see it, and an unknown consumer won't self-identify from a notice with no reason to connect to their own system.
- **vertex-analytics's numbers show both failure halves concretely**: a 3-hour-20-minute outage from a surprise dependency (audit failure), and 11 days / ~4,400 requests of zombie traffic from an unverified decommission — with a post-incident audit finding 4 real consumers against 2 known ones going in.
- **A real deprecation process has five pieces**: minimum notice period through a required channel, pre-announcement dependency audit, communicated migration target and cutover plan, verified decommission, and a separately-tracked data retention/deletion policy.
- **"Announced sunset date passed" and "serving capacity actually torn down" are two different claims** — only checking the first is exactly the mistake that let zombie traffic run for 11 days unnoticed.
- **Data retention and serving decommission run on separate timelines** — a model's training data or logs may carry a regulatory retention requirement independent of whether the model itself is still running.

---

## Quick Check: Fill in the Blanks

1. A model is __________ when it's superseded but still deliberately reachable; it's retired only once serving capacity is verified gone.
2. A dependency audit should query real access logs and call graphs — not __________, which is the platform team's mental model, not evidence.
3. vertex-analytics's dependency audit, run after the incident, found __________ total consumers of pricing-model-v2, though the platform team had only been aware of 2 going in.
4. The dashboard outage caused by the surprise dependency lasted __________ hours and 20 minutes before it was traced back to the retired model.
5. The legacy batch job kept calling the "retired" endpoint for __________ days after the announced shutdown date, at roughly 400 requests a day.
6. "Decommission verified" means confirming the load balancer target group has __________ healthy backends — not assuming it from the fact that nobody's developing the model anymore.
7. Data retention and serving __________ should run on separate timelines, governed by separate obligations, not conflated into one decision made at retirement time.

**Answers:** 1. deprecated — 2. team memory — 3. 4 — 4. 3 — 5. 11 — 6. zero — 7. decommission

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-12/session-12.5-quiz.md`](../../assessments/quizzes/week-12/session-12.5-quiz.md) · Answer key: [`assessments/answer-keys/week-12/session-12.5-quiz-answers.md`](../../assessments/answer-keys/week-12/session-12.5-quiz-answers.md)

Interview-style questions for this topic:

1. *"Why should retirement require the same rigor as promotion, given that they look like opposite operations?"*
2. *"Explain why a dependency audit has to run before a shutdown date is announced, not during the notice period."*
3. *"Walk through the vertex-analytics incident and name the two distinct failure modes — not just 'they didn't communicate well.'"*
4. *"Design a real deprecation process for a production model, including what 'decommission verified' actually has to check."*
5. *"Why should data retention/deletion be a separate checklist item from decommissioning the serving endpoint, rather than one combined decision?"*

---

## Core path — guided activity

**Build a deprecation tracker.** You'll write a small Python script that takes `model_consumers.json` — a dependency audit derived from access logs — and `deprecation_schedule.json` — vertex-analytics's deprecation schedule, including whether each decommission was actually verified — and flags consumers still calling a model past its sunset date, specifically distinguishing genuine zombie traffic from a merely-late log entry. Full instructions: [`codebase/exercises/week-12/session-12.5/`](../../codebase/exercises/week-12/session-12.5/).

## Pro path — extended challenge

You'll design a **fleet-wide deprecation plan** for vertex-analytics: given a 12-model portfolio with 6 candidates for retirement this year, decide which 3 are actually safe to retire and in what order, the notice-period and dependency-audit process to run before announcing each one, and a decommission-verification checklist — including how to handle a model whose audit surfaces an unresolved data-retention obligation. Full instructions: [`chapters/session-12-5-model-retirement-and-deprecation/project/index.html`](../../chapters/session-12-5-model-retirement-and-deprecation/project/index.html).

## What's next

Session 12.6 — **Week 12 Lab: Mini Build Day** — pulls the whole week together into one hands-on build. Its pipeline touches promotion directly, which is the mirror-image process of this session's retirement: the same registry, the same kind of explicit gate, run in the other direction.
