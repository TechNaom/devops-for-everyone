# Session 1.4: The ML/AI Lifecycle vs. the Software Lifecycle

**Week:** 1 — Foundations & DevOps Culture
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

This is the session that explains why this program is called "DevOps for Everyone" and not just "DevOps." Every week from here forward keeps the real fundamentals — you'll still learn Linux, Kubernetes, and Terraform in full. But threaded through every one of those weeks is a second question this session exists to justify: what changes once a model, a prompt, or a retrieval pipeline is part of what you're shipping and operating?

Session 1.2 walked through the software delivery lifecycle — commit, build, test, deploy, operate — as a loop DevOps practice tightens and speeds up. That loop is real and it's the backbone of how software has been built for two decades. The uncomfortable fact this chapter has to establish: an AI-powered feature doesn't just plug into that same loop with an extra step added. Parts of it have a genuinely different shape, and if you monitor, test, and deploy an ML/AI system as if it were an ordinary software service, it will pass every check you know how to write and then quietly fail in production anyway. Understanding exactly where and why that happens is the foundation the rest of this course's AI-specific content builds on — Week 3's CI for ML, Week 6's model serving patterns, Week 10's AI observability, and Week 12's full MLOps/LLMOps lifecycle all exist to answer the gaps this session identifies.

---

## Part 1: Two Different Shapes of Lifecycle

### Recap: the software delivery lifecycle

Session 1.2's shape: a developer commits code, a build turns that code into a runnable artifact, a test suite validates the artifact against a fixed set of expectations, a deploy puts the artifact in front of real users, and an operate phase keeps it healthy — feeding incidents and metrics back to inform the next commit. The defining property is that this loop is **linear and event-driven**: nothing happens to the running system unless someone commits a change. Ship version 1.4.0, and it behaves identically on day one and day ninety, until a developer deliberately ships 1.4.1.

### What is... the ML/AI lifecycle?

The ML/AI lifecycle covers the same territory — get something built and keep it running — but its stages differ in kind, not just name:

1. **Data collection and curation** — gathering and cleaning training data, or the documents a retrieval system searches over.
2. **Feature engineering, or prompt/context design** — for a traditional ML model, deciding what signals feed it; for an LLM-based system, designing the prompt, retrieval strategy, and context the model sees at inference time.
3. **Training or fine-tuning** — for many of the systems you'll build in this course, there's no training step at all: just prompting a pretrained model, retrieving context for it (RAG), or wiring it into an agent, with no weights changing on your side.
4. **Evaluation** — checking performance against a held-out or curated dataset.
5. **Deployment and serving** — putting the system in front of real traffic, with its own infrastructure concerns for large models (Week 6).
6. **Monitoring for drift and degradation** — watching not just uptime and latency, but whether output *quality* holds up as real-world inputs evolve.
7. **Retraining or re-prompting** — closing the loop, but triggered not only by a developer's decision to ship something new, but by evidence that the existing model or prompt has quietly stopped working.

### Why the shape difference is the whole point

Notice what's missing compared to software: there's no clean equivalent of "ship it and it stays the way you shipped it." Traditional software has a build-once, ship, iterate-on-the-next-release cadence — the artifact is inert between deploys. An ML/AI system's behavior isn't fully determined by its code; it's determined by code *plus* the data it was trained on, the documents it retrieves, or the specific version of a third-party model API it calls — none of which stay frozen the way a compiled binary does. That gives an ML/AI system a **cyclical** problem software mostly doesn't have: it can degrade on its own, with zero commits and zero deploys, purely because the world it operates in changed. Software doesn't spontaneously get worse while you're not looking. ML/AI systems regularly do.

This is why "DevOps for Everyone" treats MLOps/LLMOps as a layer on top of DevOps rather than a separate discipline: every software-lifecycle stage still happens, but two or three genuinely new stages get inserted, and the operate phase has to watch for a failure mode — quality drift with no code change — a standard software dashboard was never built to see.

---

## Part 2: Non-Determinism Breaks Traditional Testing

### What is... non-determinism, in this context?

Traditional software testing rests on an assumption rarely stated out loud: **same input, same output.** A unit test asserting `add(2, 2) == 4` is trustworthy precisely because that function returns `4` every time, forever, unless someone edits the code — which is what makes exact-match assertions a valid testing strategy for ordinary software.

LLM-based systems break that assumption directly. The same question asked twice can get two differently-worded (occasionally differently-substanced) answers, even at a fixed temperature, from how sampling interacts with the serving infrastructure. Ask it again after the model provider ships a silent version update, and behavior can shift on inputs that used to work — with no changelog and no code diff on your side to explain it. Traditional ML models are more deterministic at inference time, but carry a related problem: a model retrained on new data can change predictions on inputs it used to handle correctly, even though the *serving code* never changed.

### What this breaks

- **CI test assertions.** A suite of `assert response == expected_value` checks is worthless against a system that legitimately produces different valid phrasings of a correct answer on different runs — you either get constant false-positive failures on genuinely fine output, or someone loosens the test until it accepts almost anything.
- **Rollback assumptions.** Reverting to a previous artifact restores previous behavior exactly for a container image. It doesn't fully hold for "revert to the previous prompt" if the underlying model API has moved on since, or "revert to the previous model" if the world it now serves has already shifted.

### What replaces exact-match testing

Not "stop testing" — a change in what a passing test *means*. ML/AI evaluation typically runs the system against a **golden dataset**: a curated, representative set of inputs with known-good expected characteristics, checked with acceptable-range or property-based comparisons rather than string equality — similarity above a threshold, required facts present, forbidden content absent, format and latency constraints satisfied. Week 3's "CI for Machine Learning" builds out the full mechanics of running that as a CI gate. For now: once output legitimately varies run to run, "did it match exactly" stops being meaningful, and "did it stay within an acceptable range on a representative set of cases" becomes the question that matters.

---

## Part 3: Data as a First-Class Dependency

### The dependency model software already understands

Ordinary software has a mature model of dependencies: code libraries pinned to specific versions in a lockfile, changed deliberately via a commit that shows up in a diff and a changelog. If a library upgrade breaks something, `git blame` and the dependency diff tell you exactly what changed and when.

### What is... data as a dependency?

ML/AI systems carry a second, parallel dependency category traditional software mostly doesn't: **data**. Training data, fine-tuning datasets, and — for RAG systems — the documents retrieved at inference time all shape behavior as much as code does, but don't live in a code repository and don't show up in a pull request diff.

This creates problems traditional dependency management doesn't have to solve:

- **Data changes continuously**, often on its own schedule, disconnected from any code release — a RAG document store gets documents added and removed constantly, outside the application's deploy cycle entirely.
- **Data versioning is a genuinely harder problem than code versioning.** A codebase diffs cleanly, line by line. A training set or document corpus can be gigabytes to terabytes, with no cheap, readable equivalent of `git diff`.
- **Data can silently degrade behavior in ways a code diff never surfaces.** A RAG store accumulating outdated or duplicate documents degrades retrieval quality — and nothing about the application's code changed, so a code review or deploy audit finds nothing wrong.

### The practical consequence

Treating data with the same seriousness as code — versioning it, reviewing changes to it, tracking provenance — isn't optional cleanliness; it's the only way to answer "why did this system's behavior change" when the answer isn't in the code. Week 3 addresses this head-on with data and model versioning as CI gates — "what changed" for an AI system requires checking two histories, the code's and the data's, instead of one.

---

## Part 4: Drift — Behavior Changes Without a Deploy

### What is... drift?

Drift is when a model or prompt that performed well at launch degrades in production *purely because the real-world input distribution shifted* — no code change, no redeploy, often no data change on your side at all. The world moved; the system didn't move with it. **Data drift** (covariate shift) is when incoming inputs' statistical properties change — different vocabulary, a shifting customer base. **Concept drift** is when the actual relationship between inputs and correct outputs changes — what counted as a "good" answer a year ago no longer reflects current features or pricing. Both produce the same symptom: a system that used to perform well starts performing worse, with nobody touching a line of code.

### Why this is unique to this lifecycle

Contrast with traditional software: an ordinary web service's behavior doesn't spontaneously change on its own. If a checkout flow worked correctly last Tuesday, it works the same way this Tuesday unless someone deployed a change in between — and if it broke, that deploy is the first place anyone looks. Traditional DevOps monitoring is built entirely around this assumption: dashboards track uptime, latency, error rates, CPU/memory — signals that flag *infrastructure* problems and correlate cleanly with deploys. None of those signals are built to notice a model's answers have gotten quietly less accurate while every server stays green.

That gap — infrastructure health looking perfect while output quality silently erodes — is exactly what Week 10's "Observability for AI Systems" closes, adding drift monitoring and quality-focused signals on top of the standard three pillars (metrics, logs, traces).

---

## A Worked Scenario: The Feature That Passed Every Test and Broke Anyway

A team ships an LLM-powered support-ticket triage feature: it reads an incoming message and drafts a suggested category and a first-pass reply for a human agent to review. In staging, it clears evaluation against a golden dataset of 200 representative tickets and ships. Every standard DevOps signal looks great after launch: uptime, normal latency, near-zero errors.

Three months later, agents start noticing the suggested categories and drafts feel "off" more often. Nobody shipped a code change. Nobody touched the prompt. The model API version is unchanged. So what happened? The product changed underneath the system: two new subscription tiers launched, a policy change shortened the return window, and a wave of tickets described a since-fixed bug. None of that shows up as a deploy. It shows up as **drift** — the real-world distribution of incoming tickets shifted, and the golden dataset from three months ago no longer reflects what the system is actually seeing today.

Traditional DevOps monitoring wouldn't catch this — nothing it watches for is wrong; the service is healthy by every infrastructure metric that exists. What would catch it: periodically sampling live production inputs and comparing their statistical profile (vocabulary, topic distribution, length) against the golden dataset's, flagging divergence past a threshold; tracking a proxy quality signal over time, like the rate at which agents override the suggested category, and alerting on upward creep; and re-running the golden-dataset evaluation periodically, not just at launch, since the dataset itself can go stale. That's the combination Week 10 builds out in full — and it's the direct answer to this scenario's failure mode: a system with perfect infrastructure health and steadily eroding real-world usefulness.

---

## Points to Remember

- **The ML/AI lifecycle inserts genuinely new stages** — data collection/curation, prompt/context design or training, evaluation against golden datasets, and drift monitoring — with no equivalent in the standard commit-build-test-deploy-operate loop.
- **Software is linear and event-driven; ML/AI systems are cyclical** — an ML/AI system's behavior can degrade with zero code changes, purely because data or the real world shifted underneath it.
- **Non-determinism breaks exact-match testing and simple rollback assumptions** — the same input can legitimately produce different outputs, so acceptable-range, golden-dataset evaluation replaces exact-match assertions (Week 3 goes deep here).
- **Data is a first-class dependency with no equivalent of a lockfile diff** — training data, fine-tuning sets, and retrieved documents shape behavior as much as code does, but rarely show up in a code review.
- **Drift is the operational reality unique to this lifecycle** — a model or prompt that worked at launch can silently degrade as the real-world input distribution shifts, which is why AI systems need quality-focused monitoring on top of standard infrastructure metrics (Week 10).
- **This session is the "why" behind the rest of the AI content in this course** — Week 3 (CI for ML), Week 6 (model serving), Week 10 (AI observability/drift), and Week 12 (full MLOps/LLMOps lifecycle) each close one specific gap identified here.

---

## Quick Check: Fill in the Blanks

1. The software delivery lifecycle is fundamentally __________ and event-driven — nothing about a shipped system's behavior changes unless someone commits a change.
2. For many LLM-based systems, there is no training step at all — the lifecycle instead centers on __________, retrieval, and agent design.
3. Traditional software testing assumes "same input, same __________," which is the assumption non-determinism directly breaks.
4. Instead of exact-match assertions, ML/AI evaluation typically checks output against a __________ dataset using acceptable-range or property-based checks.
5. Unlike code, __________ rarely shows up in a pull request diff, even though it shapes system behavior just as much.
6. __________ is when a model or prompt that worked well at launch degrades in production purely because the real-world input distribution shifted, with no code change involved.

**Answers:** 1. linear — 2. prompt/context design (prompting) — 3. output — 4. golden — 5. data — 6. Drift

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-01/session-1.4-quiz.md`](../../assessments/quizzes/week-01/session-1.4-quiz.md) · Answer key: [`assessments/answer-keys/week-01/session-1.4-quiz-answers.md`](../../assessments/answer-keys/week-01/session-1.4-quiz-answers.md)

Interview-style questions for this topic:

1. *"How is the ML/AI lifecycle genuinely different in shape from the standard software delivery lifecycle, not just longer?"*
2. *"Why doesn't traditional CI's exact-match assertion style work for testing an LLM-powered feature, and what replaces it?"*
3. *"Why is data considered a 'first-class dependency' for ML/AI systems, and how is that different from how software manages library dependencies?"*
4. *"An AI feature passes every test in staging, ships, and then silently gets worse three months later with no code changes. Walk through what likely happened and how you'd detect it."*

---

## Core path — guided activity

**Drift Detector.** You'll write a small, offline Python script that computes a basic statistical drift signal between a baseline dataset and a "current" dataset with a shifted distribution, and flags when that signal crosses a threshold — making "drift" a concrete, measurable thing instead of an abstract idea. Full instructions: [`codebase/exercises/week-01/session-1.4/`](../../codebase/exercises/week-01/session-1.4/).

## Pro path — extended challenge

You'll extend the drift detector to track multiple signals at once against a slightly more realistic synthetic multi-feature dataset, combine them into a single weighted alert score, and reason about how you'd tune that score's thresholds and weights in a real production setting.

## What's next

Session 1.5 — **Blameless Postmortems & the DevOps Culture Shift** — moves from the technical divergence covered here to the cultural discipline of incident review that actually changes behavior, whether the incident involved ordinary software or a drifting model.
