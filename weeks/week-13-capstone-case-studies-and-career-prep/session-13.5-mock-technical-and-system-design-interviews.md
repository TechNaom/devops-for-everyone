# Session 13.5: Mock Technical & System-Design Interviews (AI Architect Track)

**Week:** 13 — Capstone, Case Studies & Career Prep
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Every session in this program has ended with an interview-questions page — strong answer, red flags, a follow-up — because the discipline of defending what you know under a real follow-up question is not separate from actually understanding it; it's the same skill, tested from a different angle. This session is where that discipline gets its own dedicated rehearsal, spanning the whole 13-week arc rather than one session's material: system design, behavioral, and technical questions for the specific role this program has been building you toward — an **AI Architect**, someone who owns infrastructure decisions across containers, Kubernetes, IaC, GitOps, cloud/platform engineering, observability, security/FinOps, and MLOps/LLMOps, not a narrow specialist in exactly one of them. This chapter is shorter on new material and longer on structure and worked examples, because the actual content bank — the thing you'll spend most of your prep time with — lives in this session's `interview-questions.html`, the largest one in the program.

---

## Part 1: What an AI Architect Interview Actually Tests

### Breadth, one real depth, and communication — not encyclopedic recall

An AI Architect interview is not testing whether you can define every term from Weeks 1–12 correctly. It's testing three different things at once, and conflating them is the most common way strong candidates underperform: **breadth** (can you reason correctly about a domain you don't work in daily — Session 9.1's landing-zone material, say, if your day job is mostly Kubernetes), **depth in at least one area** (can you go past the definition into the trade-off, the failure mode, the number, the way this program's worked incidents did all thirteen weeks), and **communication under follow-up** (can you defend a design decision when someone pushes back, without either caving instantly or refusing to update your position with new information).

**Core path**: for this session, that means being able to answer a question from any of the eight domains below at the "concept plus one real trade-off" level — the Core-path bar this program has held throughout. **Pro path**: it means having at least two domains where you can go three or four follow-ups deep, the way this program's Pro-path projects have been building toward all along, and being ready to connect a decision in one domain to a consequence in another (an autoscaling choice's effect on cost attribution, a GitOps choice's effect on rollback speed) the way corvus-desk's own build days forced you to.

<div class="what-is">
<span class="label">What is... the "eight domains" this track actually covers?</span>
Containers (Weeks 4), Kubernetes (Weeks 5–6), Infrastructure as Code (Week 7), CD/GitOps (Week 8), cloud/platform engineering (Week 9), observability/SRE (Week 10), security/FinOps (Week 11), and MLOps/LLMOps (Week 12) — the same eight layers Session 13.1 mapped corvus-desk's own architecture onto. An AI Architect interview draws from all eight because the role's actual job is integrating them, the same reason this whole week's capstone thread spans all eight rather than living in just one.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>An AI Architect interview tests breadth, real depth in at least one area, and communication under follow-up — not encyclopedic recall of every term.</li>
<li>The eight domains map directly to Weeks 4–12, the same layers Session 13.1 mapped corvus-desk's architecture onto.</li>
<li>Core path: concept-plus-one-trade-off in any domain. Pro path: three or four follow-ups deep in at least two domains, with cross-domain connections.</li>
</ul>
</div>

---

## Part 2: The System-Design Interview Structure

### A repeatable framework, not memorized answers

System-design interviews reward structure more than any other interview type, because an unstructured answer — jumping straight to "I'd use Kubernetes and a vector database" — signals that you design by reaching for familiar tools rather than reasoning from requirements. A repeatable structure: **(1) clarify requirements and constraints** (scale, latency bar, budget, team size — the same questions Session 13.1's scope brief forces you to answer for your own capstone); **(2) sketch the architecture at a high level** before drilling into any one component; **(3) go deep on the two or three components that matter most for this specific problem**, explaining the trade-off at each, not every component equally; **(4) discuss failure modes and how the design degrades**, not just how it works when everything goes right; **(5) state what you'd cut or simplify given a real time/team constraint**, the same scope discipline Session 13.1's wave-9 cohort learned the hard way.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">system-design-answer-structure.txt</span>
</div>
<pre><code>1. CLARIFY   -- scale, latency bar, budget, team size, what's out of scope
2. SKETCH    -- high-level architecture, named layers, before any deep dive
3. GO DEEP   -- 2-3 components that matter most for THIS problem, with trade-offs
4. DEGRADE   -- failure modes: what breaks first, and what the fallback is
5. CUT       -- what you'd simplify given a real team/time constraint, and why</code></pre>
</div>

**Core path**: practice running this five-step structure out loud against a prompt like "design a model-serving platform for an internal support tool" before you're in a real interview — the structure itself is a skill, separate from the domain knowledge. **Pro path**: practice noticing when an interviewer's follow-up is actually testing step 4 or step 5 in disguise ("what happens if traffic 10x's overnight?" is asking you to degrade the design; "you have two engineers and six weeks" is asking you to cut it) and naming which step you're in as you answer, so the interviewer can see the structure, not just the content.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A five-step structure: clarify requirements, sketch the architecture, go deep on 2-3 components that matter most, discuss failure modes, state what you'd cut.</li>
<li>An unstructured answer that jumps straight to tools signals reaching for familiar technology rather than reasoning from requirements.</li>
<li>Core path: practice the structure itself as a separate skill. Pro path: recognize which step a follow-up question is actually probing, and name it.</li>
</ul>
</div>

---

## Part 3: Behavioral Questions for This Track

### Why "tell me about an incident" is really a system-thinking question

Behavioral questions for an AI Architect role aren't a soft-skills detour from the technical material — they're testing the exact same system-thinking this program's worked incidents (atlas-freight, halcyon-retail, meridian-health, and the rest) have been building all along, just asked about *your own* experience instead of a case study. "Tell me about an incident you handled" is testing whether you can separate symptom from root cause from contributing factor (Session 13.2's whole point) about your own work, under the added pressure of it being personal. "Tell me about a decision you made that you'd revisit" is testing whether you can hold a design decision and its trade-off honestly, without either defending it reflexively or throwing it under the bus retroactively.

**Core path**: prepare 2–3 real stories from your own capstone build (Sessions 13.3–13.4 gave you real material — a drift incident, a cost-attribution gap you traced, an adversarial test that caught something) structured the same way this program structures every worked incident: symptom, root cause, contributing factors, fix, and what you'd do differently. **Pro path**: prepare at least one story where the honest answer isn't flattering — a design choice that turned out wrong, a scope cut you'd reconsider — because refusing to name one signals you either haven't built anything real yet or aren't being straight about it, and both read badly to an experienced interviewer.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Behavioral questions for this track test the same system-thinking as the technical material, applied to your own experience instead of a case study.</li>
<li>Prepare 2-3 real stories from your own capstone build, structured as symptom/root cause/contributing factors/fix, the same way this program's worked incidents are structured.</li>
<li>Include at least one honest, unflattering story — a wrong decision or a scope cut you'd reconsider — since refusing to name one reads badly to an experienced interviewer.</li>
</ul>
</div>

---

## Part 4: A Worked Mock Walkthrough

### "Design the LLM serving layer for corvus-desk at 10x scale"

Here's a compressed worked example of the five-step structure applied to a realistic prompt, showing what a strong answer's shape looks like (the full interview-questions.html has many more, in strong-answer/red-flag/follow-up format):

**Clarify**: "Is this the same corvus-desk workload — internal support tool, English-only, human-reviewed drafts — just at 10x today's ticket volume? And is the constraint scale, latency, cost, or all three?" (Establishing the actual constraint before designing against an assumed one.)

**Sketch**: keep the same four-layer shape (retrieval service, LLM gateway, GPU-backed inference pool, GitOps-managed deployment) — 10x scale is a scaling problem for this architecture, not a reason to redesign it from scratch, and saying so out loud is itself a signal of good judgment.

**Go deep**: the GPU inference pool's autoscaling policy (Session 13.2's exact material — GPU memory, not CPU, as the scaling metric) and the LLM gateway's rate-limiting/caching layer (Week 9.5) both need real attention at 10x; the Dockerfile and GitOps configuration don't meaningfully change.

**Degrade**: at 10x scale, a naive design might see GPU memory exhaustion cascade the same way halcyon-retail's did — the answer should reference the pre-warming and alerting fix directly, not just say "we'd add more pods."

**Cut**: given a real constraint (say, a 2-week timeline), the honest cut is deferring a multi-region deployment in favor of a single well-autoscaled region with a documented plan for the next phase — not silently ignoring the regional question.

<details class="go-deeper">
<summary>Go Deeper: what makes this a strong answer versus a merely correct one?</summary>
<p>
A merely correct answer names the right components. A strong answer does two things a correct-but-generic answer skips: it explicitly reuses a real, already-justified decision (Session 13.2's GPU-memory autoscaling metric) instead of re-deriving a generic answer from scratch, showing the interviewer you actually understand *why* that choice was made, not just that it's the "right" answer; and it names a specific failure mode from lived experience (halcyon-retail's cascade) rather than a generic "it might fail under load." Interviewers calibrate heavily on specificity — a candidate who can cite a real number, a real threshold, or a real incident shape is read as someone who has actually done this, not someone who has memorized a system-design checklist.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A worked mock walkthrough applies the five-step structure concretely — clarifying the actual constraint, keeping the architecture's shape stable at higher scale, going deep only where scale actually bites.</li>
<li>Reusing a real, already-justified decision (like Session 13.2's GPU-memory autoscaling choice) reads stronger than re-deriving a generic answer from scratch.</li>
<li>Specificity — a real number, threshold, or incident shape — is what separates a strong answer from a merely correct one.</li>
</ul>
</div>

---

## Points to Remember

- **An AI Architect interview tests breadth, real depth in at least one area, and communication under follow-up** — not encyclopedic recall of every term across Weeks 1–12.
- **The eight domains map directly to Weeks 4–12** — containers, Kubernetes, IaC, GitOps, cloud/platform engineering, observability/SRE, security/FinOps, and MLOps/LLMOps.
- **A five-step system-design structure**: clarify, sketch, go deep on what matters most, discuss degradation/failure modes, state what you'd cut.
- **Behavioral questions test the same system-thinking as the technical material**, applied to your own experience — prepare real stories from your capstone build, structured as symptom/root cause/fix.
- **Include at least one honest, unflattering story** — refusing to name a wrong decision or a scope cut reads badly to an experienced interviewer.
- **Specificity separates a strong answer from a merely correct one** — a real number, a real threshold, a real incident shape, not a generic checklist recitation.

---

## Quick Check: Fill in the Blanks

1. An AI Architect interview tests breadth, real depth in at least one area, and __________ under follow-up.
2. The eight interview domains map directly to Weeks __________ through 12 of this program.
3. The five-step system-design structure is: clarify, sketch, go deep, degrade, and __________.
4. "What happens if traffic 10x's overnight" is really asking you to __________ the design.
5. Behavioral questions for this track test the same system-thinking as the technical material, applied to your own __________.
6. A strong candidate prepares at least one story that is honest and __________, not just flattering successes.
7. Reusing Session 13.2's real GPU-memory autoscaling decision reads stronger than __________ a generic answer from scratch.

**Answers:** 1. communication — 2. 4 (four) — 3. cut — 4. degrade — 5. experience — 6. unflattering — 7. re-deriving

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-13/session-13.5-quiz.md`](../../assessments/quizzes/week-13/session-13.5-quiz.md) · Answer key: [`assessments/answer-keys/week-13/session-13.5-quiz-answers.md`](../../assessments/answer-keys/week-13/session-13.5-quiz-answers.md)

This session's full interview-question bank — one deep question per domain across all eight layers, plus rapid-fire review — lives in `interview-questions.html`, linked below. It is deliberately the largest interview-questions page in the program.

## Core path — guided activity

**Build a mock-interview self-scorer.** You'll write a small Python script that scores a set of your own written interview answers against a rubric of required elements (a number, a named trade-off, a failure mode) and flags which answers are still too generic. Full instructions: [`codebase/exercises/week-13/session-13.5/`](../../codebase/exercises/week-13/session-13.5/).

## Pro path — extended challenge

You'll do a **full mock system-design interview**, in writing: a realistic AI-platform prompt, a worksheet walking through all five structure steps, and a worked reference answer to compare against. Full instructions: [`chapters/session-13-5-mock-technical-and-system-design-interviews/project/index.html`](../../chapters/session-13-5-mock-technical-and-system-design-interviews/project/index.html).

## What's next

Session 13.6 — **Capstone Demo Day & Program Wrap** — closes M4, walks through demo day itself, and ties the full 13-week arc together.
