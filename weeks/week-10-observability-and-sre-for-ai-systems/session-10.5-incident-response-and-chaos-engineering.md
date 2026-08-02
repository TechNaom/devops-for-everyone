# Session 10.5: Incident Response & Chaos Engineering

**Week:** 10 — Observability & SRE for AI Systems
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Sessions 10.1 through 10.4 built the machinery to *know* something is wrong — the three pillars, golden signals, SLOs, and error-budget/burn-rate alerting that fires before a human ever has to notice a problem by accident. Session 1.5 built the discipline to *learn* from a wrong that already happened — the blameless postmortem, an information-elicitation strategy for extracting the true, complete story of an incident once it's over. This chapter fills the gap sitting between those two: what actually happens *during* the incident, between the alert firing and the postmortem being written. That gap is not improvisation, and treating it as improvisation is exactly how a team with excellent monitoring and an excellent postmortem template still has slow, chaotic, and inconsistent incidents — because nothing in between was ever designed. Incident response is a structured process with defined roles and a defined sequence, on-call discipline is what keeps that process staffed and functioning under real 3 AM conditions, and chaos engineering and game days are how a team finds the gaps in all of it *before* a real outage does.

---

## Part 1: Incident Response Is a Process, Not Improvisation

### The four-stage shape

A real incident, run well, has the same basic shape every time, and each stage answers a different question:

- **Detect.** Something signals that things are wrong. Session 10.2/10.3's golden-signals and burn-rate machinery exists specifically to make this an automated, fast signal — an alert fires because error rate crossed a threshold or an SLO's error budget is burning too fast — rather than a customer support ticket arriving twenty minutes after the problem started. A customer complaint is a valid detection path, but it is structurally the *worst* one available: it's slower (someone has to notice, then decide to report it, then the report has to reach an engineer), noisier (one complaint could be anything, including user error), and it tells you nothing about scope or severity the way a dashboard-driven alert does. Every dollar spent on Week 10's observability machinery is, among other things, an investment in never depending on that path.
- **Triage / declare.** Detecting a signal and deciding "this is a real incident, and we're formally responding to it" are two different moments, and treating them as the same moment is a common failure — a team that waits for consensus before declaring loses minutes it can't get back. Declaring an incident does two concrete things: it names the severity, and it assigns an **incident commander (IC)** — a specific person whose job for the duration of the incident is coordinating the response, not fixing it.
- **Mitigate.** Stop the bleeding. This is deliberately *not* the same step as understanding why it happened — Part 1 comes back to this distinction because it's the single most commonly skipped discipline in incident response.
- **Resolve.** Service is confirmed restored to normal, the incident is formally closed, and — per Session 1.5 — the postmortem process begins.

<div class="what-is">
<span class="label">What is... an incident commander, precisely?</span>
The incident commander is the role responsible for *coordinating* the response — tracking what's been tried, deciding what to try next, managing communication to stakeholders, and deciding when to declare the incident resolved. The IC does not have to be, and often should not be, the person actually debugging the system. Coordinating a response and deep-diving a stack trace are different cognitive tasks that both demand full attention; a person doing both simultaneously does each one worse than a person doing either one alone. The best debugger in the room is not automatically the best person to run the incident — that's an easy assumption to default to (senior engineer walks in, senior engineer takes charge of everything) and it's wrong often enough that naming the IC role explicitly, in advance, as a distinct job matters more than picking the "best" person for it in the moment.
</div>

### Mitigate before you understand — on purpose

Here is the discipline most teams get backwards under pressure: **the instinct during an active outage is to understand what's happening before acting, and that instinct is usually wrong.** Every minute spent diagnosing root cause live, during an active outage, is a minute the outage continues for every affected user. A rollback that restores service — reverting to the last known-good state — is very often a better first move than a live diagnosis, *specifically because it doesn't require understanding the failure at all*. You don't need to know why the last deploy broke things to know that un-deploying it probably fixes things.

This is exactly why Session 8.x's GitOps and rollback machinery exists: making "revert to the last known-good state" fast, low-risk, and requiring no deep understanding of the failure is a mitigation strategy, built in advance, specifically so that mitigation doesn't have to wait on root-cause analysis. Root-cause analysis is real, necessary work — it's just deliberately deferred to the postmortem, where it can be done carefully, by people who aren't also trying to keep a system up at the same time.

<div class="real-world">
<span class="label">Mitigate first, understand later — a concrete case</span>
An API's p99 latency triples immediately after a deploy. The on-call engineer's instinct is to start reading the diff, checking recent commits, tailing logs — genuinely useful debugging instincts, just applied at the wrong moment. The correct first move is: roll back the deploy. If latency drops back to normal within a minute of the rollback, the incident is mitigated — users are no longer affected — and the team now has a much easier, lower-pressure investigation ahead of it: comparing the reverted commit against its parent, in the postmortem, with time to actually think. If the engineer had instead spent fifteen minutes reading the diff live, users would have experienced fifteen more minutes of tripled latency for a diagnosis that the postmortem could have produced just as well, twenty minutes later, with a system that was already healthy again.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Incident response has four stages — detect, triage/declare, mitigate, resolve — and each answers a different question.</li>
<li>Detection from an automated alert (golden signals, SLO burn rate) beats detection from a customer complaint on every axis: speed, noise, and scope information.</li>
<li>The incident commander coordinates the response and is not automatically the person fixing it — coordinating and deep-debugging are different skills, and doing both at once means doing both worse.</li>
<li>Mitigation is usually correct before root-cause analysis: a rollback that restores service, without requiring anyone to understand why the failure happened, is often the best first move — root-cause analysis is real work, deliberately deferred to the postmortem.</li>
</ul>
</div>

---

## Part 2: On-Call Discipline

Good incident response depends on a functioning on-call system underneath it, and "functioning" means three specific, concrete things — not just "someone is reachable."

### Escalation paths

A clear escalation path answers, in advance, two questions: **who gets paged first**, and **who backs them up if the first person doesn't respond within a defined time**. Without a defined secondary and a defined timeout, "the primary didn't answer" silently becomes "nobody is responding," which is a much worse failure mode than a single missed page — it's an entire incident with no one aware it's happening. The timeout itself has to be short enough to matter (a 45-minute acknowledgment window on a page for a customer-facing outage isn't really an escalation path, it's a very slow one) and defined precisely enough that "did the primary acknowledge in time" is a fact anyone can check, not a judgment call made in the moment.

### Runbooks

A runbook is a written, specific procedure for a common or anticipated failure mode — written calmly, in advance, by someone who has time to think clearly, rather than improvised by someone who's been paged awake and is running on adrenaline and a partial picture. This is Session 7.1's "specification beats memory" argument again, applied to a different layer: a specification you can review and correct in daylight is more reliable than whatever a stressed, sleep-interrupted engineer can reconstruct from memory at 3 AM, in the same way a declared infrastructure spec is more reliable than console state nobody wrote down. A good runbook for a specific alert answers, concretely: what does this alert mean, what's the fastest safe mitigation, what commands or dashboards does the responder actually need, and who do they escalate to if the standard mitigation doesn't work. "No runbook" doesn't mean an incident can't be handled — it means the on-call engineer is improvising a procedure live, for the first time, during the worst possible moment to be improvising it.

### Sustainable rotation design

An on-call schedule that burns people out produces *worse* incident response, not just an unhappy team — this is an operational and staffing concern, not a wellness nicety layered on top of the "real" engineering discussion. A sleep-deprived or resentful on-call engineer makes measurably worse decisions under pressure: slower pattern recognition, worse judgment about when to escalate versus push through alone, and a higher chance of a mitigation mistake made by someone too depleted to think clearly. A rotation that pages one person constantly, with no relief, is not a more dedicated on-call setup — it's a system quietly degrading its own incident-response quality every time it runs, and the cost shows up during exactly the incidents where quality matters most.

<div class="real-world">
<span class="label">The escalation path that paged nobody</span>
A team's on-call schedule lists a primary and secondary for every rotation — on paper, a complete escalation path. Six months later, an alert fires at 2 AM. The primary's phone is on silent after a run of back-to-back on-call weeks (the rotation had no relief built in, so the same two people had covered every week for two months). The secondary, per the schedule, is a former teammate who left the company four months earlier — their name was never removed from the paging tool. The alert pages two people, effectively, into a void: one who can't hear it, one who doesn't work there anymore. The incident is discovered ninety minutes later, by a different engineer starting their morning who happens to check the dashboard. Nothing about the *escalation policy's structure* was wrong — primary, secondary, and a timeout all existed on paper. What was missing was the discipline to keep the schedule itself current and the rotation itself humane, which is exactly the kind of gap a game day (Part 4) is built to surface before it costs ninety real minutes.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A clear escalation path defines who gets paged first, who backs them up, and how long the primary has before escalation triggers — without all three, a missed page can mean the incident goes unnoticed by anyone.</li>
<li>Runbooks are written, specific procedures for anticipated failures, written calmly in advance rather than improvised under pressure — "specification beats memory," applied to incident response.</li>
<li>Sustainable rotation design is an operational necessity, not a wellness nicety: a burned-out on-call engineer makes measurably worse decisions under pressure, which degrades incident response quality directly.</li>
</ul>
</div>

---

## Part 3: Chaos Engineering — Controlled Failure, Not Chaos for Its Own Sake

**Chaos engineering** is the practice of deliberately injecting controlled failure into a system — killing a random pod, introducing artificial network latency, simulating a dependency outage — specifically to find weaknesses *before* they cause a real incident, rather than discovering them for the first time during one. The name is slightly misleading: the entire value of the practice comes from the word "controlled," not from the word "chaos."

### The line between chaos engineering and a self-inflicted outage

Doing this recklessly — randomly breaking things in production with no plan — isn't chaos engineering, it's just an outage the team caused itself, with none of the learning benefit an incident's postmortem would normally produce, because nobody was watching it as an experiment. Doing it properly requires four things, all present *before* the experiment starts:

- **A defined blast radius.** Exactly what's allowed to be affected, and — just as importantly — what is explicitly *not* allowed to be affected. "Kill a pod" is not a blast radius; "kill one pod in the canary deployment serving 2% of traffic, and nothing else" is.
- **A rollback plan.** A known, fast way to stop the experiment and restore normal behavior the moment something looks worse than expected.
- **Staging before production.** The same experiment run in staging first, where a mistake in the experiment's own design costs nothing real, before it's ever run against production traffic.
- **Humans watching, ready to abort.** This is the requirement that most separates real chaos engineering from a self-inflicted incident: someone is actively observing the system's behavior throughout the experiment, with the explicit authority and a fast mechanism to stop it immediately if it's not behaving as predicted. An unobserved or unbounded chaos experiment isn't a smaller, safer version of chaos engineering — it's just a self-inflicted outage that happened to be on purpose.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Chaos engineering deliberately injects controlled failure to find weaknesses before a real incident finds them for you.</li>
<li>Its value comes specifically from being controlled and observed — a defined blast radius, a rollback plan, staging before production, and humans actively watching with authority to abort.</li>
<li>An unbounded or unobserved chaos experiment isn't a lighter version of the practice — it's a self-inflicted outage with none of the deliberate learning benefit.</li>
</ul>
</div>

---

## Part 4: Game Days — Practicing the Whole Process, Not Just the System

A **game day** is a scheduled, deliberate practice incident — using chaos engineering, a tabletop/simulated scenario, or both — that exercises the *entire* incident-response process end to end: detection, escalation, mitigation, and the postmortem. The critical thing a game day is built to find is gaps in the **process**, not just gaps in the system. Chaos engineering on its own can tell you a service doesn't handle a dependency outage gracefully. A game day built around that same chaos experiment can additionally tell you the on-call schedule pages someone who left the company, the runbook for this exact failure mode doesn't exist, or the dashboard everyone assumes shows the right signal doesn't actually show the thing you need to diagnose this specific simulated failure — all of which are true regardless of whether the underlying system handled the failure well or badly, and none of which a purely technical chaos experiment, run without the surrounding process, would ever surface.

### Why this matters more for AI infrastructure specifically

Session 8.1 and 8.5 both made the same point from the delivery side: rolling back a model deployment is heavier than rolling back a typical stateless service, because it can mean re-loading multi-gigabyte weights onto GPU nodes rather than simply re-pointing traffic at a previous container image. That same asymmetry is exactly as true during an incident as it is during a routine release — a model-serving incident's mitigation path is genuinely different from the generic web-service playbook, and a game day for an AI platform needs to rehearse *that specific heavier path*, not just assume the generic runbook transfers unchanged. A team that only ever practices game days against stateless services will walk into their first real model-serving incident having never actually timed how long their own "rollback" takes when the artifact being rolled back is a multi-gigabyte checkpoint instead of a container tag.

<div class="real-world">
<span class="label">The 12-Minute Rollback Nobody Had Tested</span>
A platform team's first real model-serving incident: a newly promoted checkpoint starts producing a sharp spike in low-confidence, low-quality outputs shortly after rollout. The on-call engineer, following the team's existing (generic, web-service-shaped) runbook, does exactly what Part 1 argues is usually correct — mitigate first, understand later — and initiates a rollback to the previous model version. What the runbook didn't say, because nobody had ever actually rehearsed this specific mitigation before, is that reverting the model version means unloading the current weights and re-loading the previous checkpoint — around 40GB — onto the serving GPU nodes. That takes twelve minutes. Nobody planned for twelve minutes, because nobody had ever timed it: not the on-call engineer running the incident, not the runbook's author, not anyone on the team, because this exact mitigation had never been tested outside of a real, live emergency. A game day built around this exact scenario beforehand — deliberately promoting a bad checkpoint in a controlled experiment and rehearsing the rollback — would have surfaced the twelve-minute number in a low-stakes rehearsal instead of a real outage, and let the team make a deliberate choice ahead of time: accept twelve minutes as a known, documented mitigation time written into the runbook, or invest in a warm standby of the previous checkpoint specifically to cut that number down, before it mattered during an outage affecting real users.
</div>

### What a game day is built to find

A well-run game day, afterward, should have surfaced concrete, specific gaps — not a vague "it went okay" — matched to Part 1 through Part 3's structure:

- **Detection gaps:** did the alert that was supposed to fire actually fire, and did it fire on the right signal?
- **Escalation gaps:** did the page reach a real, current, available human — not someone who left the company or someone already three weeks into an unrelieved on-call stretch?
- **Runbook gaps:** did a runbook exist for this failure mode at all, and if it did, was it accurate — did it name the right dashboards, the right commands, and the right expected timings (like a 40GB weight reload taking twelve minutes)?
- **Mitigation-path gaps:** for AI infrastructure specifically, does the mitigation path assume a stateless-service rollback that doesn't actually apply to a model artifact?

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A game day rehearses the entire incident-response process end to end — detection through postmortem — specifically to find gaps in the process, not just the system.</li>
<li>A model-serving incident's mitigation path is heavier than a stateless service's, the same way its rollback is heavier during a routine release — a game day for AI infrastructure has to rehearse that specific heavier path, not assume the generic playbook transfers.</li>
<li>The value of a game day is a documented, specific finding — a missing runbook, a stale escalation path, an untested mitigation time — discovered on a day when nothing real is at stake, instead of during a real outage.</li>
</ul>
</div>

---

## Points to Remember

- **Incident response has four stages — detect, triage/declare, mitigate, resolve** — and detecting from an automated alert (golden signals, burn rate) beats detecting from a customer complaint on every axis.
- **The incident commander coordinates the response and is not automatically the best debugger in the room** — coordinating and deep-debugging are different skills, and one person doing both does both worse.
- **Mitigation usually belongs before root-cause analysis, not after** — a rollback that restores service, without requiring anyone to understand the failure, is often the correct first move; deep understanding is deliberately deferred to the postmortem.
- **A clear escalation path needs a defined primary, a defined secondary, and a defined timeout** — without all three, a missed page can mean nobody is aware an incident is happening at all.
- **Runbooks are a specification written calmly in advance, not a procedure improvised under pressure** — "specification beats memory," applied to incident response instead of infrastructure.
- **Sustainable on-call rotation design is an operational necessity** — a burned-out or resentful on-call engineer makes measurably worse decisions under pressure, degrading incident response directly.
- **Chaos engineering's value comes from being controlled and observed** — a defined blast radius, a rollback plan, staging first, and humans watching with authority to abort; without those, it's a self-inflicted outage, not an experiment.
- **A game day exercises the whole incident-response process, not just the system** — its job is finding gaps like a missing runbook or a stale escalation path while nothing real is at stake.
- **A model-serving incident needs its own rehearsed mitigation path** — reverting a model version can mean reloading tens of gigabytes of weights, not just re-pointing traffic, and that cost should be a known, tested number, not a surprise discovered live during a real outage.

---

## Quick Check: Fill in the Blanks

1. Detecting an incident from an automated alert is faster and less noisy than detecting it from a __________.
2. The __________ coordinates an incident response and is not automatically the person who fixes it.
3. During an active outage, __________ before root-cause analysis is usually the correct order, because every minute spent understanding why is a minute the outage continues.
4. A clear escalation path needs a defined primary, a defined secondary, and a defined __________ before escalation triggers.
5. A __________ is a written, specific procedure for a failure mode, written calmly in advance rather than improvised under pressure.
6. Chaos engineering's value comes from being controlled and __________ — a defined blast radius, a rollback plan, and humans ready to abort.
7. A game day is built to find gaps in the __________, not just gaps in the system.
8. Reverting a model version can mean reloading tens of gigabytes of __________ onto GPU nodes, not just re-pointing traffic.

**Answers:** 1. customer complaint — 2. incident commander — 3. mitigation — 4. timeout — 5. runbook — 6. observed — 7. process — 8. weights

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-10/session-10.5-quiz.md`](../../assessments/quizzes/week-10/session-10.5-quiz.md) · Answer key: [`assessments/answer-keys/week-10/session-10.5-quiz-answers.md`](../../assessments/answer-keys/week-10/session-10.5-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk through the four stages of incident response, and explain why 'mitigate' and 'understand root cause' are deliberately separate steps."*
2. *"Why shouldn't the incident commander automatically be the best debugger in the room?"*
3. *"What three things does a clear escalation path need to define, and what happens when one of them is missing?"*
4. *"What's the difference between chaos engineering done properly and a self-inflicted outage? What four things have to be true before an experiment starts?"*
5. *"Why does a game day for a model-serving platform need to rehearse a different mitigation path than a generic web-service game day?"*

---

## Core path — guided activity

**Build an on-call escalation and runbook-match simulator.** You'll write a small Python script that takes an on-call schedule (`oncall_schedule.json` — primary/secondary per rotation, with a response-time threshold), a simulated incident timeline (`incident_events.json`), and a runbook index (`runbooks.json`), and produces an incident-response quality report: whether escalation to the secondary should have triggered, whether a runbook existed for the incident's type (flagging a "no runbook — improvising" gap), and the total time-to-mitigation — highlighting process gaps against policy, not just narrating what happened. Full instructions: [`codebase/exercises/week-10/session-10.5/`](../../codebase/exercises/week-10/session-10.5/).

## Pro path — extended challenge

You'll design a **game-day scenario plan for a model-serving platform's heavier rollback path** — which failure to inject, what blast radius, what to observe, and what "success" means for the exercise — plus the on-call runbook that should exist afterward based on what the game day is expected to reveal. Full instructions: [`chapters/session-10-5-incident-response-and-chaos-engineering/project/index.html`](../../chapters/session-10-5-incident-response-and-chaos-engineering/project/index.html).

## What's next

Session 10.6 — **Week 10 Lab: Mini Build Day** — integrates everything from this week's observability and SRE material into a single hands-on build.
