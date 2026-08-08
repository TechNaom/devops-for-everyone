# Session 13.1: Capstone Kickoff

**Week:** 13 — Capstone, Case Studies & Career Prep
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Twelve weeks of this program have each ended in a Mini Build Day — a contained, single-session artifact you could finish in one sitting. The capstone is different on purpose: it's the one deliverable in this entire program built to survive contact with an actual scoping conversation, the kind every one of those weeks quietly assumed away by handing you a pre-scoped brief. Nobody hands you a pre-scoped brief on the job. A stakeholder describes a vague pain point, and the first real skill an AI-platform engineer exercises isn't Terraform or Kubernetes — it's turning that vague pain point into a project with boundaries, a rubric, and a plan a team of one (or a few) can actually finish. This chapter is where you do that, for a single running thread — `corvus-desk`, an AI support-ticket triage and knowledge assistant — that the rest of this week's build days (13.3, 13.4) and demo day (13.6) will all extend. Skip real scoping and you get exactly what this chapter's worked example shows: a cohort that tried to build everything and had nothing to demo.

---

## Part 1: Why Capstones Need a Real Scope, Not a Cool Idea

### The gap between "an idea" and "a scoped project"

"Build an AI platform" is not a project — it's a category. It has no boundary that tells you when you're done, no rubric that tells you whether what you built actually works, and no way to say in a job interview six months from now what, specifically, you built and why you built it that way. A **scope brief** is the artifact that turns a category into a project: a problem statement, a defined set of users, an explicit list of what's in and out of scope, and a rubric that can be checked, not just felt.

This is the same discipline Session 1.2 applied to the software delivery lifecycle and Session 3.2 applied to designing a build pipeline — stages and gates, not vibes — just one level up, applied to the shape of an entire project instead of a single change. **Core path**: for this capstone, that means writing your own one-page scope brief before touching any code, using the `corvus-desk` brief in Part 2 as your worked template. **Pro path**: it means treating scope as something you *actively defend against scope creep* over four build sessions, the same way an architect defends a system's boundaries against a stream of "just one more thing" requests from stakeholders who don't feel the cost of saying yes.

<div class="what-is">
<span class="label">What is... a scope brief, precisely?</span>
A scope brief is a short written document — one page is plenty — that answers four questions before any build work starts: who is this for (the users and their actual pain point), what does it do (the minimum feature set that counts as solving that pain point), what does "done" look like (a checkable rubric, not a feeling), and what is explicitly out of scope (the features you're deliberately not building, named out loud, so nobody quietly assumes they're coming). The fourth question is the one most first-time capstones skip, and it's the one that matters most — an unscoped project doesn't fail because nothing gets built, it fails because everything *partially* gets built.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>"Build an AI platform" is a category, not a project — it has no boundary, no rubric, and no answer to "what did you actually build."</li>
<li>A scope brief answers four questions: who is this for, what does it do, what does "done" look like, and what's explicitly out of scope.</li>
<li>Naming what's out of scope, out loud, is the step most first-time capstones skip — and the one that prevents everything getting half-built instead of a smaller set of things getting fully built.</li>
</ul>
</div>

---

## Part 2: The corvus-desk Brief

### The problem

`corvus-labs` is a 200-person SaaS company. Its support team fields roughly 1,400 tickets a week, and a growing share of them are repeat questions answerable from existing documentation and a customer's own account history — but agents spend an average of 6 minutes per ticket just finding the right doc and the right account facts before they can even start drafting a reply. The team wants an internal tool: an assistant that retrieves the right internal docs and ticket history for a given question, looks up live account status through an internal API, and drafts a reply for a human agent to review and send — never auto-sending anything itself.

That's `corvus-desk` — the single running capstone thread for this program's last week. It is deliberately not "a chatbot": it's a full AI-platform build, because a support-ticket assistant genuinely needs everything Weeks 1–12 covered to be safe to run in front of paying customers' data.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">corvus-desk-scope-brief.md</span>
</div>
<pre><code>WHO:    corvus-labs support agents (internal tool, not customer-facing)
WHAT:   retrieve relevant docs + ticket history (RAG) + look up live
        account status (agent tool-use) -> draft a reply for human review
DONE:   see the Definition of Done rubric in Part 3 -- checkable, not felt
OUT OF SCOPE (named, not implied):
  - auto-sending replies without a human review step
  - multi-language support (English only for this capstone)
  - a training pipeline that fine-tunes a model from scratch
    (this build uses an existing hosted or open-weight model + RAG,
    per Session 9.4's building-blocks framing -- not a research project)
  - a public-facing customer chat surface (internal tool only)</code></pre>
</div>

### Mapping requirements to the stack you already have

Every piece of `corvus-desk` maps to a specific week of this program, which is exactly why it's the right capstone shape — it's not new material, it's the integration exercise the previous twelve weeks were building toward.

| corvus-desk requirement | Draws on |
|---|---|
| Containerized retrieval + serving service | Week 4 — Containers Deep Dive |
| Deployed to a scheduled, autoscaled cluster | Weeks 5–6 — Kubernetes Fundamentals & Production Scale |
| Cluster and networking provisioned reproducibly | Week 7 — Infrastructure as Code |
| Deploys via a Git-declared desired state | Week 8 — Continuous Delivery & GitOps |
| Model-serving/gateway layer, landing-zone-style account structure | Week 9 — Cloud & AI Platform Engineering |
| SLOs, dashboards, on-call-worthy alerting | Week 10 — Observability & SRE for AI Systems |
| Secrets management, prompt-injection defenses, GPU/token cost attribution | Week 11 — Security, Compliance, Cost & FinOps for AI |
| Eval gates, canary promotion, retirement-ready lifecycle discipline | Week 12 — MLOps/LLMOps Deep Dive |

**Core path**: build enough of each layer to demonstrate you understand what it's for and can operate it — a working RAG service behind a gateway, deployed via GitOps, with basic dashboards. **Pro path**: build the layer *and* defend a specific trade-off decision at each one — why this autoscaling policy, why this re-validation cadence, why this cost-attribution model — the way an architect has to when a stakeholder asks "why not just do it the simple way?"

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>corvus-desk: an internal tool retrieving docs + ticket history and looking up live account status to draft (never auto-send) a reply for a corvus-labs support agent.</li>
<li>What's explicitly out of scope matters as much as what's in scope — no auto-send, English only, no from-scratch fine-tuning, internal tool only.</li>
<li>Every layer of corvus-desk maps to a specific week (4 through 12) — this capstone is an integration exercise, not new material.</li>
</ul>
</div>

---

## Part 3: The Four Milestones and the Definition of Done

### M1 through M4

The capstone spans four sessions of this week, each with a checkable milestone — the same gate discipline Session 12.1 applied to model promotion, applied here to your own build:

**M1 — Core service, provisioned and deployed (Session 13.3).** A containerized RAG service (retrieval + generation over a small internal-docs corpus) deployed to a Kubernetes cluster provisioned via Infrastructure as Code, released through a GitOps-managed pipeline. Acceptance: the service answers a 15-query golden set with retrieval recall@5 ≥ 0.8, and a fresh `terraform apply` + GitOps sync reproduces the whole environment from a clean state.

**M2 — Agent tool-use layer (Session 13.3, second half).** The assistant can call a mock "account status" tool and incorporate the result into a drafted reply, with the tool call logged and bounded — it cannot call anything outside an explicit allowlist. Acceptance: 10 scenario prompts each produce a reply that correctly incorporates the tool result, with zero out-of-allowlist tool-call attempts across the test set.

**M3 — Observability, security, and cost (Session 13.4).** SLOs and dashboards for latency and retrieval freshness, secrets pulled from a vault rather than hardcoded, a documented prompt-injection defense at the infrastructure boundary, and a cost-attribution report by simulated team. Acceptance: one SLO has a real alerting rule attached, and the cost report attributes 100% of a sample token-usage log to a requesting team with no "unknown" bucket.

**M4 — MLOps lifecycle and demo (Session 13.6).** An eval gate that blocks a regressing retrieval-quality change from promoting, a canary rollout plan for a new model or prompt version, and a 5–7 minute demo. Acceptance: a deliberately regressed candidate is caught and blocked by the eval gate in a dry run, and the demo script covers problem, architecture, a live (or recorded) walkthrough, and one real trade-off you'd revisit with more time.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Four milestones, each tied to a specific build session: M1 core service (13.3), M2 agent tool-use (13.3), M3 observability/security/FinOps (13.4), M4 MLOps lifecycle + demo (13.6).</li>
<li>Every milestone has a numeric, checkable acceptance bar — recall@5 ≥ 0.8, zero out-of-allowlist tool calls, one real alerting rule, 100% cost attribution, a regression the eval gate actually catches.</li>
<li>The Definition of Done is a rubric you check against, the same discipline Session 12.1 applied to model promotion gates.</li>
</ul>
</div>

---

## Part 4: The Failure Mode — the wave-9 Cohort That Scoped Nothing

### What went wrong

A prior cohort of this program — internally referred to as **wave-9**, six learners working the capstone week part-time alongside day jobs — set out to build "a full multi-tenant AI platform with fine-tuning, five different retrieval strategies benchmarked against each other, a custom eval framework, and a public demo site," across the same four build sessions this chapter allots to `corvus-desk`. Nobody in wave-9 wrote a scope brief. Nobody named anything out of scope. By the end of Session 13.4's build day, the cohort had: a partially working retrieval pipeline with three of the five strategies stubbed out, no deployed service (still running on a laptop), no observability, and a fine-tuning script that had never successfully completed a training run. **At demo day, zero of the six had anything they could actually run in front of the group.** Every one of them had *touched* an impressive amount of surface area. None of them had *finished* anything.

### Naming the specific failure

This wasn't a skill problem — every wave-9 learner had passed Weeks 1–12. It was a scoping failure with a specific, nameable shape: **breadth chosen over depth, with no explicit cut list.** Five retrieval strategies instead of one working strategy meant no single path ever got deployed, monitored, or demoed end to end. A from-scratch fine-tuning pipeline — explicitly out of scope for `corvus-desk`'s own brief in Part 2, and for good reason — ate the time budget that should have gone to GitOps, observability, and a working demo.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">wave-9-vs-scoped-cohort.txt</span>
</div>
<pre><code>WAVE-9 (no scope brief, no cut list):
  retrieval strategies attempted:   5 (0 fully working end to end)
  deployed, running service:        no -- laptop only
  observability:                    none
  fine-tuning pipeline:             attempted, never completed a run
  demo day outcome:                 0 of 6 had a runnable demo

A LATER COHORT (scope brief + named cut list, corvus-desk-style):
  retrieval strategy attempted:     1 (fully deployed, GitOps-managed)
  deployed, running service:        yes -- reproducible from IaC + GitOps
  observability:                    1 SLO, 1 real alert, cost report
  fine-tuning pipeline:             explicitly out of scope, not attempted
  demo day outcome:                 6 of 6 had a runnable demo</code></pre>
</div>

<details class="go-deeper">
<summary>Go Deeper: isn't cutting scope just "doing less"? Doesn't that undersell what you actually know?</summary>
<p>
No — and this is the exact judgment call an AI-platform architect makes constantly, not just in a capstone. A shipped, observable, GitOps-deployed retrieval service with one real SLO and a demo you can actually run demonstrates more hire-able signal than five half-built retrieval strategies you can only talk about, because the first one proves you can close a loop — take something from idea to running, monitored, defensible infrastructure — and the second only proves you can start things. Interviewers (Session 13.5 goes deep on this) consistently probe for exactly this: "walk me through something you built end to end," not "list everything you've experimented with." Scope cuts aren't about doing less work; they're about guaranteeing the work you do finish is the work that actually demonstrates the skill.
</p>
</details>

### How this connects to the rest of Week 13

This session's scope brief and milestone plan is what Sessions 13.3 and 13.4 build against directly — the reference build in each of those sessions is `corvus-desk`'s own M1–M3 done according to exactly the rubric in Part 3. Session 13.2 and 13.4 also each carry a real-world case study — `halcyon-retail`'s autoscaling incident and `meridian-health`'s stale-index incident — chosen because each one is a version of a mistake `corvus-desk`'s own build has to actively defend against. Session 13.5 is where the discipline of defending a scoped, finished build under follow-up questions gets rehearsed directly, in mock-interview form. Session 13.6 is where M4 finishes and the whole thing gets demoed.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>wave-9 attempted five retrieval strategies, a from-scratch fine-tuning pipeline, and a public demo site with no scope brief and no cut list — result: 0 of 6 learners had a runnable demo.</li>
<li>The failure was breadth over depth with no explicit cut list, not a skills gap — every wave-9 learner had passed Weeks 1–12.</li>
<li>A finished, deployed, observable, single-strategy service beats five unfinished ones — both as a capstone and as interview signal, which Session 13.5 covers directly.</li>
</ul>
</div>

---

## Points to Remember

- **"Build an AI platform" is a category, not a project** — a scope brief (who, what, done, out of scope) is what turns it into one.
- **corvus-desk**: an internal support-ticket assistant for corvus-labs, retrieving docs + ticket history and calling an account-status tool to draft (never auto-send) replies — explicitly not a chatbot, not a fine-tuning research project.
- **Four milestones, each with a numeric acceptance bar**: M1 core service (13.3), M2 agent tool-use (13.3), M3 observability/security/FinOps (13.4), M4 MLOps lifecycle + demo (13.6).
- **wave-9's failure**: five retrieval strategies attempted, zero finished, no deployed service, no observability, a never-completed fine-tuning run, and zero runnable demos out of six learners.
- **The fix is naming a cut list out loud** — what's explicitly out of scope matters as much as what's in, and a finished, narrow build beats a broad, unfinished one, both as a capstone and as interview signal.
- **Every layer of corvus-desk maps to a specific week (4–12)** — this capstone is the integration exercise the whole program was building toward, not new material.

---

## Quick Check: Fill in the Blanks

1. A scope brief answers who it's for, what it does, what "done" looks like, and what's explicitly __________.
2. corvus-desk's assistant drafts replies for __________ review — it never auto-sends.
3. corvus-labs support agents spend an average of __________ minutes per ticket finding the right doc and account facts before drafting a reply.
4. M1's acceptance bar requires retrieval recall@5 of at least __________.
5. The wave-9 cohort attempted __________ different retrieval strategies and finished zero of them end to end.
6. At wave-9's demo day, __________ of 6 learners had anything they could actually run.
7. wave-9's fine-tuning pipeline was attempted but never completed a __________.

**Answers:** 1. out of scope — 2. human — 3. 6 — 4. 0.8 — 5. five (5) — 6. zero (0) — 7. training run

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-13/session-13.1-quiz.md`](../../assessments/quizzes/week-13/session-13.1-quiz.md) · Answer key: [`assessments/answer-keys/week-13/session-13.1-quiz-answers.md`](../../assessments/answer-keys/week-13/session-13.1-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk me through how you'd scope an ambiguous 'build an AI platform' request into an actual project."*
2. *"What belongs in an explicit out-of-scope list, and why does naming it matter as much as naming what's in scope?"*
3. *"A capstone/project team tried to do too much and shipped nothing demoable. What specifically went wrong, and how would you have caught it earlier?"*
4. *"Describe corvus-desk's architecture and how it maps to the infrastructure layers a real AI platform needs."*
5. *"How do you decide a milestone's acceptance criteria so it's checkable and not just a feeling?"*

---

## Core path — guided activity

**Build a scope-brief validator.** You'll write a small Python script that checks a filled-in capstone `scope.json` against a required-fields checklist — problem statement, users, in-scope items, out-of-scope items, and a rubric — and flags anything missing before a team wastes a build session on an unscoped idea. Full instructions: [`codebase/exercises/week-13/session-13.1/`](../../codebase/exercises/week-13/session-13.1/).

## Pro path — extended challenge

You'll write your **own capstone scope brief and milestone plan**, using the `corvus-desk` brief in Part 2 as a worked template, defending your own in/out-of-scope cuts and acceptance criteria the way an architect defends scope decisions to a stakeholder. Full instructions: [`chapters/session-13-1-capstone-kickoff/project/index.html`](../../chapters/session-13-1-capstone-kickoff/project/index.html).

## What's next

Session 13.2 — **Real-World Case Study Day I** — walks through `halcyon-retail`'s GPU-autoscaling incident during a flash sale, a case study chosen because it's exactly the kind of failure `corvus-desk`'s own M1 build in Session 13.3 has to design around from the start.
