# Session 12.1: The Model Lifecycle, End to End

**Week:** 12 — MLOps/LLMOps Deep Dive
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Session 1.4 drew a line between the software lifecycle you already know — write code, review it, merge it, deploy it, roll it back if it breaks — and the ML lifecycle, which adds a step nothing in Weeks 1–11 prepared you for: a model isn't just code, it's code plus data plus a training run plus a set of validation metrics, and all four of those have to stay linked to each other or the artifact becomes unauditable. This chapter is where that distinction stops being conceptual. A trained model is not "done" the moment it beats a validation benchmark in a notebook — it has to move through a lifecycle with real gates: experiment, candidate, staging, production, deprecated, retired — the same way a code change has to move through review, CI, and a deploy pipeline before Session 3.4's gates let it merge. Skip the gates for a model and you don't get a stylistic shortcut, you get exactly what this chapter's worked example shows: a company that can no longer answer "what is actually running in production" with any confidence, and a six-hour outage during peak season because of it.

---

## Part 1: The Lifecycle Stages and What Each Gate Actually Checks

### Six stages, not two

Most teams that ship their first model in production think in terms of exactly two states: "not deployed" and "deployed." The model lifecycle actually has six meaningful stages, and treating any of them as interchangeable with its neighbor is where things go wrong:

**Experiment** — a model trained and evaluated informally, usually in a notebook, against a held-out split of whatever data was on hand. Nothing about an experiment is a promise; most experiments are thrown away, and that's correct — it's the cheapest stage to be wrong in.

**Candidate** — an experiment that cleared a first bar (beat the current production model, or some fixed baseline, on the metric that matters) and has been promoted into a registry entry: a training run ID, a dataset version, a set of validation metrics, and a model artifact hash, all linked together. A candidate is not running anywhere yet. It's a claim, backed by evidence, that this specific artifact is worth testing further.

**Staging** — the candidate is now serving real or replayed traffic, but not as the system of record. This is where shadow deployment (the candidate runs alongside the champion, its predictions logged but never returned to users) and canary validation (the candidate serves a small, deliberately limited slice of real traffic) happen. Staging exists to answer a question a notebook cannot: does this model behave the way its offline metrics predicted, once it meets real, messy, live input?

**Production (champion)** — the model currently serving the traffic that matters, the one the business is actually relying on. Only one model per task should hold this title at a time, and getting here should require passing an explicit eval gate — Session 12.4 goes deep on what a real one looks like — not just "it seemed fine in staging."

**Deprecated** — a model that has been superseded by a new champion but is being kept around deliberately: for a rollback window, for auditability, or because some downstream consumer hasn't migrated yet. Deprecated is a state with a plan attached, not a synonym for "forgotten."

**Retired** — no longer served anywhere, and no longer expected to be. Session 12.5 covers what actually has to happen for a model to be retired safely — it is not the same operation as deleting a file, for reasons that session builds out in full.

<div class="what-is">
<span class="label">What is... a model registry, precisely?</span>
A model registry is the system of record that tracks every model artifact that has ever been promoted past the experiment stage: its current lifecycle stage, the training run that produced it, the dataset version and code commit it was trained against, its validation metrics, and its promotion/deprecation history. It is not a folder of pickle files with descriptive names — a registry entry is a row in a database (or an MLflow/Weights & Biases/SageMaker Model Registry record) that can answer "what is this, exactly, and how do I know" without anyone needing to remember or reconstruct the answer. Session 9.4 covers model registries as one of the standard building blocks of an AI platform; this chapter is about why skipping one is not a shortcut, it's a liability with a delayed invoice.
</div>

### Why the gate between stages matters more than the stage names

The stage names are the least important part of this model. What matters is that moving from one stage to the next requires clearing a specific, checkable condition — the same principle Session 3.4 applied to code moving through CI before it can merge, just one stage earlier in the pipeline. An experiment becomes a candidate when it beats a baseline *and* gets a registry entry with a linked training run. A candidate becomes a production champion when it passes an eval gate in staging *and* someone with the authority to make that call signs off. Without an explicit, checkable gate at each transition, "deployed" stops meaning "passed the process" and starts meaning "someone ran it once and it seemed fine" — which is exactly the failure mode Part 3 of this chapter is built around.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>The model lifecycle has six meaningful stages — experiment, candidate, staging, production (champion), deprecated, retired — not just "deployed" vs. "not deployed."</li>
<li>A model registry is the system of record linking every promoted model to its training run, dataset version, code commit, and validation metrics — not a folder of files with descriptive names.</li>
<li>What matters more than the stage names is that each transition requires clearing a specific, checkable gate — the same principle Session 3.4 applies to code merging through CI, one stage earlier in the pipeline.</li>
</ul>
</div>

---

## Part 2: Why "It Works in a Notebook" Isn't Infrastructure

### The gap between a working model and a production dependency

A model that beats a validation benchmark in a notebook has proven exactly one thing: that a specific set of weights, evaluated against a specific held-out slice of data, produced a specific number. It has not proven that the number will hold up against live traffic, that the model can be reproduced if the file is lost, that anyone besides the person who trained it can explain what data it saw, or that it can be safely replaced when something better comes along. Treating "it works in a notebook" as equivalent to "it's ready for production" skips over everything that makes a model *infrastructure* rather than a one-off artifact: versioning, lineage, staged promotion, and monitoring.

**Versioning** means every promoted model artifact has an immutable identifier — not a filename someone typed by hand, but a hash or a registry-assigned version tied to the exact training run that produced it. A filename like `eta_model_v3_FINAL_v2.pkl` is not versioning; it's a human being narrating their own uncertainty in the filename, and it carries none of the guarantees a real version does — nobody can look at that string and know what data trained it, what its metrics were, or whether "FINAL" was actually final.

**Lineage** means the registry entry for a production model links forward to a specific training run: the exact dataset version, code commit, and hyperparameters that produced this exact artifact. Lineage is what makes a model reproducible and auditable — without it, "what did this model learn from" is a question nobody can answer with certainty, only guess at.

**Staged promotion** means a model does not go from a training script to production traffic in one step. It moves through the gates in Part 1, each one designed to catch a different kind of problem before it's user-facing.

**Monitoring in production** means a champion model's behavior is continuously checked against the assumptions that got it promoted in the first place — not just uptime, but whether its input distribution still resembles what it was trained on, and whether its output quality is still where it was when it was validated.

<div class="real-world">
<span class="label">atlas-freight: the eta-predictor that nobody could explain</span>
`atlas-freight`, a logistics company, ships ETA predictions for deliveries using a model called `eta-predictor`. The model currently serving production traffic was originally trained by an ML engineer in a Jupyter notebook, evaluated against a CSV of historical delivery data sitting on their laptop, and shipped to the production inference box the same way — an `scp` of the resulting pickle file, named `eta_model_v3_FINAL_v2.pkl`, straight onto the server. No registry entry was created. No training run was logged anywhere durable. The filename's own version number (`v3`) didn't match anything in git, in any experiment tracker, or in any spreadsheet — it was just what the engineer happened to call it that day.<br><br>
This wasn't sabotage or negligence in any dramatic sense — it's the default outcome of treating a model like a script instead of a production dependency. `atlas-freight` has 8 models in various lifecycle stages as of this writing, and `eta-predictor` is not unusual among them: it's simply the one whose gap between "looks like it's in production" and "is actually traceable" got tested by a real incident, which Part 3 covers in full.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A model beating a validation benchmark in a notebook proves one number holds on one held-out slice — nothing about reproducibility, live behavior, or safe replacement.</li>
<li>Four things turn a model into infrastructure: versioning (an immutable, registry-assigned identifier, not a hand-typed filename), lineage (a link back to the exact training run, dataset, and code), staged promotion (gates, not a one-step ship), and continuous production monitoring.</li>
<li>atlas-freight's `eta-predictor` was shipped straight from a notebook via `scp`, named `eta_model_v3_FINAL_v2.pkl` — no registry entry, no training-run link, a version number that matched nothing durable.</li>
</ul>
</div>

---

## Part 3: The Failure Mode — atlas-freight's Six-Hour Rollback

### The incident

Eight months after `eta-predictor` first shipped, it's still the production champion — 214 days serving traffic with no re-validation against fresh data, well past `atlas-freight`'s own policy threshold of re-validating every 90 days, because there was no registry entry to attach that policy to and no automated way to notice the threshold had been blown through. Then, during a peak shipping week, ETA predictions start regressing badly enough that customers notice — delivery windows that are consistently, measurably wrong. An on-call engineer gets paged and needs to do the obvious thing: roll back to the previous production version of `eta-predictor`.

They open the model registry. There is no entry that matches what's actually running in production. The file hash of the champion model doesn't correspond to any registered training run — because it was never registered in the first place. Nobody on the current team can say with certainty what data `eta-predictor` was trained on, what its original validation metrics were, or how to reproduce a known-good version of it. The "rollback" turns into a reconstruction project: engineers dig through git history for an old training script, guess at which CSV snapshot it might have used, retrain something that looks plausible, and eyeball its outputs against what they remember production behaving like before the regression. **The rollback takes 6 hours and 40 minutes** — most of it spent reconstructing a candidate from guesswork, not evaluating one.

### Naming the specific failure modes

Three distinct things made this incident as bad as it was, and each is a distinct, nameable failure — not one generic "bad practices" blob:

**No registry or versioning.** "Which model is this, really?" became a genuinely unanswerable question. A filename is not an identity; a champion model with no registry entry has no durable identity at all, which means there is nothing to roll back *to* — only something to reconstruct from scratch.

**No lineage.** A production model with no linked training run cannot be reproduced or audited. This isn't just an inconvenience during an incident — it means nobody could have told you, on any ordinary Tuesday before the incident, what data the model in front of customers had actually learned from, which matters for far more than rollbacks (compliance, bias audits, debugging a slow drift long before it becomes an outage).

**Stale champions.** `eta-predictor` was promoted once, 214 days before the incident, and never re-validated — well past the 90-day policy threshold. Everyone treated "it's in production" as proof that it was still fine, which is a category error: production status proves a model was *once* validated, not that it still meets the bar today. A model can drift out of policy silently, with nothing about its "still running" status announcing that fact to anyone.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>eta-predictor served production traffic for 214 days with no re-validation — past atlas-freight's own 90-day policy threshold — before a regression during peak week forced a rollback.</li>
<li>The rollback took 6 hours 40 minutes because there was no registry entry matching the running model — engineers had to reconstruct a candidate from git history and guesswork instead of promoting a known-good registered version.</li>
<li>Three specific failure modes: no registry/versioning (no durable identity to roll back to), no lineage (the model couldn't be reproduced or audited), and a stale champion (214 days with no re-validation, with nothing flagging that the policy threshold had been blown through).</li>
</ul>
</div>

---

## Part 4: Getting It Right — Registry, Lineage, and Re-validation as Policy

### The fix atlas-freight put in place

After the incident, `atlas-freight`'s platform team made one structural change: **every promotion to the `production` stage requires four things, enforced by tooling, not memory.**

1. **A registry entry.** No model artifact reaches production without a registry record — stage, artifact hash, promotion date, last-validated date. This is the minimum bar for "this has a durable identity."
2. **A linked `training_run_id`.** Every production registry entry must point to a specific training run — the dataset version, code commit, and hyperparameters that produced it. Session 12.3 goes deep on the pipeline that connects a training run to a registry entry automatically, so this link is generated as a byproduct of training, not typed in by hand after the fact.
3. **A passing eval gate.** Promotion to production requires clearing an explicit evaluation threshold, not a subjective "looked fine in staging." Session 12.4 covers what a real eval gate looks like — the automated equivalent of the CI checks Session 3.4 put in front of a code merge, applied one layer up, to the model itself.
4. **A re-validation cadence enforced by policy, not memory.** Every production model has a `last_validated_date`, and a policy — atlas-freight settled on 90 days as a default, though Part 4's second half covers why that number shouldn't be uniform across every model — that flags any champion drifting past its threshold automatically, instead of relying on someone remembering to check.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">before-and-after-atlas-freight.txt</span>
</div>
<pre><code>BEFORE (eta-predictor, original incident):
  registry entry:        none
  training_run_id:       none -- unrecoverable
  last validated:        214 days ago (no policy enforcing re-validation)
  rollback time:         6 hours 40 minutes (reconstruct from git + guesswork)

AFTER (mandatory registry entry + training-run linkage for production promotion):
  A second, similar regression six weeks later --
  rollback time:         4 minutes (promote the prior registered version)</code></pre>
</div>

### Why the second incident took 4 minutes, not 6 hours

Six weeks after the fix shipped, a second, similar ETA-prediction regression happened. This time, the on-call engineer opened the registry, found the prior production version — a real registry entry, with a linked training run, a passing eval-gate result, and a `last_validated_date` inside policy — and promoted it back to `production`. **That rollback took 4 minutes.** Nothing about the underlying regression was easier to diagnose the second time; what changed was that "roll back" became "promote a known-good registered version" instead of "reconstruct an artifact from scratch and hope it's close enough." That's the entire economic argument for treating the model lifecycle as real infrastructure: the cost isn't paid at promotion time, it's paid — or, if you did the work, *not* paid — at incident time.

<details class="go-deeper">
<summary>Go Deeper: should every model really get the same 90-day re-validation cadence?</summary>
<p>
No — and atlas-freight's platform team revised this after the fix's first quarter in production. A 90-day default is a reasonable starting policy, but it treats a low-traffic internal model the same as a high-volume, customer-facing model like `eta-predictor`, which isn't right. The variables that should actually drive re-validation cadence are business criticality (how much damage does a stale, drifting version of this model do) and how quickly the model's input distribution actually moves in practice — a model consuming data that's seasonal or rapidly shifting needs tighter re-validation than one consuming something close to stationary. This is exactly the kind of fleet-wide policy design this session's Pro-path project is built around: given a baseline across atlas-freight's whole 8-model fleet, decide whether a uniform cadence is defensible or whether it should vary by criticality and volume, and justify the answer against the data instead of picking a number that sounds reasonable.
</p>
</details>

### How this connects to the rest of Week 12

This session's registry-and-lineage discipline is the foundation the rest of Week 12 builds on directly: **Session 12.2** covers what changes operationally once RAG and agent infrastructure sit on top of a model in production — a different kind of "what's actually running" problem, layered on top of this one. **Session 12.3** goes deep on the training-run-to-registry pipeline this chapter only sketched — how a training run's lineage gets captured automatically instead of typed in by hand. **Session 12.4** builds the real eval gate this chapter referenced as a promotion requirement. **Session 12.5** covers the other end of this lifecycle in full: what actually has to happen for a model to be safely retired, not just stopped.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>The fix: every production promotion requires a registry entry, a linked training_run_id, a passing eval gate, and a re-validation cadence enforced by policy — four checkable conditions, not tribal knowledge.</li>
<li>A second, similar regression six weeks after the fix was rolled back in 4 minutes by promoting a known-good registered version — versus 6 hours 40 minutes of reconstruction the first time.</li>
<li>A uniform re-validation cadence is a reasonable starting default, not a universal law — criticality and how fast a model's input distribution actually moves should inform how tight the cadence needs to be per model, not just per policy.</li>
</ul>
</div>

---

## Points to Remember

- **The model lifecycle has six real stages** — experiment, candidate, staging, production (champion), deprecated, retired — and what matters most is the checkable gate between each pair, not the stage names themselves.
- **A model registry is the system of record**, linking every promoted model to its training run, dataset version, code commit, and validation metrics — not a folder of files with descriptive names.
- **"It works in a notebook" is not infrastructure** — a production model needs versioning, lineage, staged promotion, and continuous monitoring, none of which a validation benchmark proves on its own.
- **atlas-freight's eta-predictor shipped straight from a notebook** via `scp`, with a filename (`eta_model_v3_FINAL_v2.pkl`) standing in for real versioning — no registry entry, no training-run linkage.
- **The incident's numbers**: 214 days in production with no re-validation (past a 90-day policy threshold), a 6-hour-40-minute rollback because there was no registered version to roll back to.
- **The fix**: mandatory registry entry, linked training_run_id, a passing eval gate, and a policy-enforced re-validation cadence for every production promotion — after which a second, similar regression was rolled back in 4 minutes.
- **Re-validation cadence shouldn't necessarily be uniform** — criticality and how fast a model's input distribution actually drifts should inform the cadence per model, not just a single default applied to an entire fleet.

---

## Quick Check: Fill in the Blanks

1. The model lifecycle stage where a model runs alongside the champion, logging predictions that are never returned to users, is called __________ deployment.
2. A model registry links every promoted model to its __________, dataset version, code commit, and validation metrics.
3. atlas-freight's original eta-predictor was shipped via `scp` with a filename standing in for real __________.
4. The eta-predictor champion model served production traffic for __________ days with no re-validation before the incident.
5. The original rollback took 6 hours and __________ minutes because there was no registered version to roll back to.
6. After the fix, a second, similar regression six weeks later was rolled back in just __________ minutes by promoting a known-good registered version.
7. Promotion to production stage should require a registry entry, a linked training_run_id, a passing __________, and a policy-enforced re-validation cadence.

**Answers:** 1. shadow — 2. training run — 3. versioning — 4. 214 — 5. 40 — 6. 4 — 7. eval gate

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-12/session-12.1-quiz.md`](../../assessments/quizzes/week-12/session-12.1-quiz.md) · Answer key: [`assessments/answer-keys/week-12/session-12.1-quiz-answers.md`](../../assessments/answer-keys/week-12/session-12.1-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk through the model lifecycle stages and explain what a 'gate' between two of them is actually checking."*
2. *"What's the difference between a model that 'works in a notebook' and a model that's ready to be treated as production infrastructure?"*
3. *"A team can't roll back a bad production model during an incident. Walk through the specific, nameable reasons this happens, using a real example."*
4. *"Design the minimum set of requirements you'd enforce before any model can be promoted to production."*
5. *"Should every model in a fleet get the same re-validation cadence? What should that decision actually depend on?"*

---

## Core path — guided activity

**Build a model registry auditor.** You'll write a small Python script that takes `model_registry.json` — atlas-freight's fleet of registered models — and `deployment_log.json` — what's actually running — and flags orphaned deployments, stale champions, and models with missing lineage. Full instructions: [`codebase/exercises/week-12/session-12.1/`](../../codebase/exercises/week-12/session-12.1/).

## Pro path — extended challenge

You'll design a **lifecycle governance policy** for atlas-freight's full 8-model fleet: promotion gate requirements per stage transition, a re-validation cadence policy (uniform, or scaled by criticality and volume), and a rollout plan for retrofitting registry and lineage onto the legacy models that predate the registry — like the original `eta-predictor`. Full instructions: [`chapters/session-12-1-the-model-lifecycle-end-to-end/project/index.html`](../../chapters/session-12-1-the-model-lifecycle-end-to-end/project/index.html).

## What's next

Session 12.2 — **RAG and Agent Infrastructure at Scale** — takes this session's "what's actually running, and how do you know" question and applies it one layer up: once retrieval and agent orchestration sit in front of a model, what changes operationally, and what new things can silently drift out of policy without anyone noticing.
