# Session 13.6: Capstone Demo Day & Program Wrap

**Week:** 13 — Capstone, Case Studies & Career Prep
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

This is the last session of a 78-session program, and it does three things that only make sense at the very end: it closes M4 — the MLOps lifecycle milestone that makes corvus-desk's build genuinely production-shaped, not just "working" — it runs an actual demo day, with the same rigor Session 1.5 asked of a blameless postmortem applied to a celebration instead of an incident, and it closes the loop on all thirteen weeks with a "done" rubric and a retro that asks the same honest question this program has asked of every worked incident: what actually happened, and what would you do differently. If Session 13.1 opened with "build an AI platform" being a category, not a project, this session closes with the proof that a category became something real — because it got scoped, built, observed, secured, and finished.

---

## Part 1: M4 — Eval Gate and Canary, the Reference Build

### Closing the MLOps loop corvus-desk has been assuming since Week 12

M1 through M3 got corvus-desk running, observable, secured, and cost-attributed. M4 closes the loop this program's Week 12 material argued was non-negotiable: a model or prompt-version change to corvus-desk cannot promote to production without passing an explicit eval gate, the same discipline Session 12.1's atlas-freight incident argued for and Session 12.4 built out in full.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">eval_gate.py (excerpt)</span>
</div>
<pre><code>def eval_gate(candidate_recall_at_5: float, champion_recall_at_5: float,
              min_absolute: float = 0.8, max_regression: float = 0.02) -> bool:
    if candidate_recall_at_5 < min_absolute:
        return False  # fails the absolute floor, regardless of champion comparison
    if champion_recall_at_5 - candidate_recall_at_5 > max_regression:
        return False  # regressed too far versus the current champion, even if above floor
    return True</code></pre>
</div>

Two independent conditions, not one — a candidate has to clear an absolute floor (0.8, M1's own bar) *and* not regress too far from the current champion (more than a 2-point drop), the same two-part gate logic Session 12.3's `ferrovia` failure showed the cost of skipping: an aggregate pass rate can hide a real regression on the metric that matters, so the gate checks the metric directly, not a rolled-up average.

`corvus-desk`'s M4 acceptance bar (Session 13.1): a deliberately regressed retrieval candidate is caught and blocked by the eval gate in a dry run. The canary plan doesn't need a second live model version actually deployed to satisfy this bar — a documented plan (traffic split, promotion criteria, rollback trigger) with a dry run of the *gate itself* is sufficient, the same scope call Session 13.1's own project worksheet suggested as a legitimate cut given a real time budget.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>M4 closes the MLOps loop: no model/prompt-version change promotes without passing an eval gate — a direct application of Session 12.1's atlas-freight argument and Session 12.4's real eval-gate material.</li>
<li>The gate checks two independent conditions: an absolute floor and a maximum regression versus the current champion — an aggregate pass rate alone can hide the regression that matters, per Session 12.3's ferrovia failure.</li>
<li>M4's acceptance bar is satisfiable with a documented canary plan and a dry-run eval-gate test — a second live model version isn't required, a legitimate scope cut given real build-day constraints.</li>
</ul>
</div>

---

## Part 2: Demo Day, Structured

### A 5–7 minute demo has a shape, not a script you improvise

A demo that rambles through everything you built, in the order you built it, is the presentation equivalent of an unstructured system-design answer — Session 13.5's exact warning, applied here. A strong demo has four parts, each with a time budget that adds up to something a real audience will actually sit through: **problem** (30–45 seconds — corvus-labs' 6-minutes-per-ticket pain point, stated concretely, not "AI is transforming support"), **architecture** (60–90 seconds — the four-layer sketch from Session 13.1, not a deep dive into every Terraform resource), **live walkthrough** (2–3 minutes — an actual query through corvus-desk, showing retrieval, the tool call, and the drafted reply, ideally including one deliberately imperfect example that shows the human-review step actually catching something), and **one real trade-off** (60–90 seconds — the same "what would you do differently" honesty Session 13.5's behavioral-question material argued for, applied to your own finished build instead of a hypothetical).

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">demo-day-time-budget.txt</span>
</div>
<pre><code>0:00-0:45   Problem       -- the concrete pain point, in numbers
0:45-2:15   Architecture  -- the 4-layer sketch, no deep Terraform dive
2:15-5:00   Live walkthrough -- a real query, including one imperfect example
5:00-6:30   One real trade-off -- what you'd revisit, and why
                                                    total: ~6.5 minutes</code></pre>
</div>

**Core path**: prepare and time your demo against this structure once before the real thing — most first attempts run long on architecture and short on the live walkthrough, exactly backwards from what an audience actually wants to see. **Pro path**: prepare for at least one follow-up question in each of the four parts, the same way Session 13.5's mock-interview prep did, so the demo isn't the whole performance — the Q&A after it is.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A demo has four parts with a real time budget: problem (concrete pain point), architecture (high-level sketch), live walkthrough (a real query, including one imperfect example), and one real trade-off.</li>
<li>An unstructured demo that rambles through everything built, in build order, is the presentation equivalent of an unstructured system-design answer.</li>
<li>Most first attempts run long on architecture and short on the live walkthrough — the opposite of what an audience actually wants to see.</li>
</ul>
</div>

---

## Part 3: The "Done" Rubric

### A checklist that spans the whole program, not just this week

"Done" for a capstone isn't a feeling — it's a checklist, the same discipline Session 13.1 opened this week with. Here's the full rubric, spanning M1–M4 and tying back to specific weeks:

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">capstone-done-rubric.txt</span>
</div>
<pre><code>M1 (Week 4, 7, 8):  [ ] recall@5 >= 0.8 on a fixed golden set
                     [ ] reproducible from a clean state (IaC + GitOps, tested)
M2 (Week 11.4):     [ ] tool-call allowlist enforced at an infra choke point
                     [ ] zero out-of-allowlist calls across 10 scenario prompts
M3 (Week 10, 11):   [ ] 1 real SLO with an attached alert
                     [ ] secrets in a vault, zero hardcoded
                     [ ] cost attribution == 100%, no unknown bucket
M4 (Week 12):       [ ] eval gate blocks a deliberately regressed candidate
                     [ ] a documented canary/promotion plan exists
Demo (Week 13.5):   [ ] 5-7 min demo, structured, timed, rehearsed once
Retro (Week 1.5):   [ ] a blameless retro completed -- see Sub-topic 4</code></pre>
</div>

Every line item on this rubric is a callback to a specific week's material, which is the entire point: a finished capstone isn't a new thing you built in Week 13, it's proof that the other twelve weeks' individual skills compose into one working system. **Pro path**: for each unchecked box, write one sentence naming specifically what's missing and why — "M3's cost attribution is at 92%, the gap is an unauthenticated health-check endpoint's requests" — not just an unchecked box with no diagnosis, the same specificity standard Session 13.5 argued interviewers actually calibrate on.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>"Done" is a checklist, not a feeling — the full rubric spans M1-M4 and ties every line item back to a specific week's material.</li>
<li>A finished capstone is proof the other twelve weeks' skills compose into one working system, not new material invented in Week 13.</li>
<li>For any unchecked box, name specifically what's missing and why — a diagnosis, not just an unchecked box.</li>
</ul>
</div>

---

## Part 4: The Retro, and Closing the 13-Week Arc

### Running your own retro the way Session 1.5 taught

Session 1.5 argued psychological safety and blameless review discipline are what actually change behavior after an incident — not blame, not a scapegoat. A capstone retro applies the exact same discipline to a finished build instead of a failure: what went well (name it specifically, not "it went fine"), what was harder than expected (and why — a skill gap, a scope misjudgment, an underestimated dependency), and what you'd do differently starting from Session 13.1's scope brief if you began again today.

<div class="what-is">
<span class="label">What is... the point of a retro on something that succeeded?</span>
A retro isn't just for failures — it's for capturing what you now know that you didn't know at the start, while it's still fresh. A capstone that "went fine" without a retro loses exactly the information a future you (in a real job, on a real team) would need: which of your estimates were wrong and by how much, which trade-off you'd make differently with hindsight, and which skill from Weeks 1–12 you now understand at a genuinely different level than you did when you first learned it. This is the same argument Session 1.5 made about blameless postmortems, minus the "blameless" part being load-bearing — there's no blame to manage here, just information worth not losing.
</div>

<details class="go-deeper">
<summary>Go Deeper: what should actually change if you did this capstone again from scratch?</summary>
<p>
The honest answer for most learners completing this program isn't "I'd build something completely different" — it's "I'd scope tighter from the start, given what I now know about how long M3's cost-attribution debugging actually takes" or "I'd write the freshness alert before the retrieval service instead of after, since Session 13.4 made the gap so concrete." The value of this question isn't originality, it's calibration: knowing, concretely, where your time estimates and technical assumptions were off, which is exactly the skill a real engineering role needs continuously, not just once at the end of a 13-week program.
</p>
</details>

### Closing the arc

This program opened in Session 1.1 by drawing a line between generic DevOps practice and what changes once GPUs, models, and LLM-serving are part of the platform — and every week since has kept both halves in view at once: the fundamentals nobody skips (Linux, Kubernetes, Terraform, CI/CD) and the AI-era layer on top of them (GPU scheduling, model registries, LLM gateways, prompt-injection defense, eval gates). corvus-desk, built across Sessions 13.1–13.6, is the proof that those two halves aren't actually separate — a real AI platform needs the fundamentals and the AI-specific layer working together, in the same system, checked against the same rigor. Whatever you build next — a real job, your own project, a different capstone — the actual transferable skill from this program isn't any single week's syntax. It's the discipline this whole week rehearsed explicitly: scope it, build it to a checkable bar, observe and secure it, close the lifecycle loop, and be honest about what you'd do differently.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A capstone retro applies Session 1.5's blameless-review discipline to a finished build, not just failures — capturing calibration, not managing blame.</li>
<li>The retro's real value is knowing concretely where your estimates and assumptions were off, the same skill a real engineering role needs continuously.</li>
<li>corvus-desk proves the program's two halves (DevOps fundamentals and the AI-era layer) aren't separate — a real AI platform needs both, working together, checked against the same rigor.</li>
</ul>
</div>

---

## Points to Remember

- **M4 closes corvus-desk's MLOps loop**: an eval gate checking two independent conditions (an absolute floor and a maximum regression versus the champion) blocks a deliberately regressed candidate in a dry run.
- **A canary plan documented and dry-run tested is sufficient for M4's bar** — a second live model version isn't required, a legitimate scope cut given real constraints.
- **A demo has four timed parts**: problem, architecture, live walkthrough (including one imperfect example), and one real trade-off — roughly 6.5 minutes total.
- **"Done" is the full rubric across M1-M4**, every line item tying back to a specific week — a finished capstone is proof the program's individual weeks compose into one working system.
- **A retro applies Session 1.5's blameless discipline to a success, not just a failure** — capturing calibration (what you now know) while it's fresh.
- **corvus-desk is the proof this program's two halves — DevOps fundamentals and the AI-era layer — work together as one system**, not two separate tracks.

---

## Quick Check: Fill in the Blanks

1. M4's eval gate checks two independent conditions: an absolute floor and a maximum __________ versus the current champion.
2. M4's canary-plan acceptance bar can be satisfied with a documented plan and a __________ of the gate itself.
3. A strong demo's four parts are problem, architecture, __________, and one real trade-off.
4. The total demo time budget is roughly __________ minutes.
5. Every line item on the "done" rubric ties back to a specific __________.
6. A retro applies Session __________'s blameless-review discipline to a finished build, not just a failure.
7. The real value of a capstone retro is __________ — knowing concretely where your estimates and assumptions were off.

**Answers:** 1. regression — 2. dry run — 3. live walkthrough — 4. 6.5 (six and a half) — 5. week — 6. 1.5 — 7. calibration

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-13/session-13.6-quiz.md`](../../assessments/quizzes/week-13/session-13.6-quiz.md) · Answer key: [`assessments/answer-keys/week-13/session-13.6-quiz-answers.md`](../../assessments/answer-keys/week-13/session-13.6-quiz-answers.md)

Interview-style questions for this topic:

1. *"Design an eval gate for a production model-promotion pipeline, and explain why it needs more than one condition."*
2. *"Structure a strong technical demo, and explain what most first attempts get wrong."*
3. *"What does a 'done' rubric actually protect against that a subjective sense of completion doesn't?"*
4. *"Why does a retro matter for a project that succeeded, not just one that failed?"*
5. *"Looking back at this program's full 13 weeks, what's the single throughline connecting DevOps fundamentals to the AI-era infrastructure layer?"*

---

## Core path — guided activity

**Build a "done" rubric checker.** You'll write a small Python script that validates a filled-in capstone status report against the full M1–M4 rubric, flagging any unchecked item that's missing a diagnosis sentence. Full instructions: [`codebase/exercises/week-13/session-13.6/`](../../codebase/exercises/week-13/session-13.6/).

## Pro path — extended challenge

You'll write **corvus-desk's own demo script and retro** — a timed, four-part demo script and a full blameless retro covering all four milestones — as the capstone's actual closing deliverable. Full instructions: [`chapters/session-13-6-capstone-demo-day-and-program-wrap/project/index.html`](../../chapters/session-13-6-capstone-demo-day-and-program-wrap/project/index.html).

## What's next

There isn't a Session 13.7. This is the end of the 13-week, 78-session arc — the next step is whatever you build next, with the same discipline this program tried to teach: scope it, build it to a checkable bar, observe and secure it, and be honest about what you'd do differently.
