# Session 12.3: Fine-Tuning Pipelines in Production

**Week:** 12 — MLOps/LLMOps Deep Dive
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Session 12.1 built the discipline of a model registry: every promoted model is versioned, lineaged, and traceable back to exactly what training run produced it. Session 12.2 argued that the infrastructure serving a model in production — retrieval indexes, agent orchestration, the operational surface around the model — deserves the same engineering rigor as the model itself. This chapter applies both arguments to one specific, high-stakes moment in the model lifecycle: the point where a newly fine-tuned candidate model is evaluated against the model it would replace, and someone — or something — decides whether to promote it. Fine-tuning gets talked about like a one-off event: you take a base model, train it on your data, and "the model" comes out the other end. In production, that framing is dangerous, because it collapses several independently-versioned things (a dataset, a base model, a set of hyperparameters, a checkpoint) into one opaque artifact, and it treats the evaluation step — the thing that decides whether this new artifact is actually better than what's currently live — as an afterthought instead of an automated, blocking gate. This chapter is built around a single incident at a company called `ferrovia` where an aggregate accuracy number said "promote" while a single hidden subcategory said "don't," and the aggregate won because nobody built a gate that could hear the subcategory. The fix generalizes directly into Session 12.4, which goes deep on evaluation infrastructure as a general discipline — this chapter is the specific, high-stakes case where getting evaluation wrong causes real, measurable harm before anyone notices.

---

## Part 1: What a Real Fine-Tuning Pipeline Actually Versions

### "The model" is not a unit of versioning

A fine-tuned model is the output of four independently-changing inputs, and treating the output as the only thing worth naming or tracking is exactly how teams lose the ability to answer "what changed?" when something goes wrong. The four things a production fine-tuning pipeline has to version, separately, are: **the training dataset** (which examples, which labels, which version of the labeling guidelines — a dataset that gains 4,000 new policy-violation examples is not the same dataset it was last month, even if it has the same filename), **the base model** (the specific checkpoint of the foundation model being fine-tuned — a provider updating their base model out from under you changes your fine-tune's behavior even if nothing else changed), **the hyperparameters** (learning rate, epochs, LoRA rank, batch size — two runs on identical data and identical base models can produce meaningfully different models), and **the resulting checkpoint** (the actual trained weights, which need their own identifier distinct from all three inputs, because the same inputs can still produce different outputs across runs due to random seeds and non-determinism in distributed training).

<div class="what-is">
<span class="label">What is... a fine-tune "version," precisely?</span>
A fine-tune version is not a single string like "v14" that means one thing — it's a record that ties together a dataset version, a base model identifier, a hyperparameter set, and a resulting checkpoint hash, all four captured at training time and stored immutably. "v14" is a convenient label for that whole record, the same way a git tag is a convenient label for a specific commit — but the label is only useful if it's backed by the full record. Session 12.1's registry is exactly where that record lives: it's the same lineage discipline this chapter assumes, applied specifically to a fine-tuning run instead of a general model artifact.
</div>

### Why this matters the moment something goes wrong

The practical reason this decomposition matters is diagnosis speed. If a fine-tune regresses in production and all you have is "v14 vs. v13," the only thing you can say is that something about v14 is worse — you can't say whether it's the new data, a base-model drift, a hyperparameter choice, or training noise. If you have the full four-part record for both versions, you can immediately rule out entire categories: same base model and same hyperparameters as the last known-good run means the regression almost certainly traces to the dataset change, which narrows an investigation from "everything about this model" to "what's different about this specific batch of new training examples." `ferrovia`'s incident, worked through in Part 3, is exactly this kind of case — the dataset changed (more recent policy-violation examples added) while the base model and most hyperparameters stayed constant, and that fact was the single most useful clue in diagnosing what actually happened, but only because it had been recorded at all.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A fine-tuned model isn't one artifact — it's the output of four independently-versioned inputs: dataset version, base model version, hyperparameters, and the resulting checkpoint, each of which can change independently of the other three.</li>
<li>"The model" as a single opaque unit is insufficient for diagnosis: when something regresses, you need to know which of the four inputs actually changed to have any chance of tracing the cause quickly.</li>
<li>This is Session 12.1's registry and lineage discipline applied specifically to fine-tuning — the same record-keeping argument, one concrete use case.</li>
</ul>
</div>

---

## Part 2: The Eval Gate as a First-Class Pipeline Stage

### Evaluation is not a dashboard you glance at before clicking deploy

The single most consequential design decision in a fine-tuning pipeline is whether the evaluation step is a **blocking, automated gate** — code that runs as part of the pipeline and can refuse to let a candidate model reach production — or an **advisory dashboard** a human is supposed to look at before manually promoting. This is the exact blocking-vs-advisory distinction Session 11.1 built for security findings, applied here to model quality instead of vulnerabilities: a blocking check fails the pipeline and prevents promotion until resolved; an advisory check just shows you a number and trusts you to read it and act correctly, every single time, with no enforcement. Session 3.4 made this same argument one stage earlier in the lifecycle — CI for machine learning meaning validation gates before merge, not after. This chapter is that same argument moved one stage later: the gate that decides whether a fine-tuned candidate is allowed to become the production champion.

<div class="what-is">
<span class="label">What is... an eval gate, precisely?</span>
An eval gate is an automated pipeline stage that runs a candidate model against a fixed evaluation suite, compares its results to the current production champion's results on the same suite, and returns a pass/fail-style verdict that the pipeline is mechanically required to respect — the candidate cannot be promoted unless the gate returns a passing verdict. It is not a report a human reads and then decides what to do with; the entire point is that promotion literally cannot happen without clearing it, the same way a blocking CI check prevents a merge regardless of how confident the developer feels about the change.
</div>

### Why "the eval suite ran and produced a number" isn't the same as "the gate did its job"

Running an eval suite and looking at the resulting number is necessary but not remotely sufficient, for the same reason turning on a scanner isn't the same as doing DevSecOps: a number without a policy that decides what counts as pass or fail, applied automatically, is not a gate — it's a metric someone might or might not act on correctly under time pressure. This chapter's whole argument depends on a specific way that gap gets exploited even when the eval suite itself is working exactly as designed and every individual number in it is accurate: the aggregate can look great while something underneath it is quietly broken, and if the "gate" is just a human looking at one blended number, nothing stops that regression from shipping. Session 12.4 goes deep on evaluation pipelines generally — building eval suites, choosing metrics, managing eval-set drift — and this chapter is the specific, worked application of that infrastructure to the one decision this session is about: should this candidate fine-tune replace the current champion.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>An eval gate is a blocking, automated pipeline stage — the candidate cannot be promoted unless it mechanically passes, the same blocking-vs-advisory distinction Session 11.1 built for security findings, applied to model quality.</li>
<li>Session 3.4's CI-for-ML validation gates and this session's eval gate are the same idea at two different lifecycle stages: pre-merge code validation versus pre-promotion model validation.</li>
<li>A number a human is supposed to read correctly under time pressure is not a gate — Part 3 shows exactly how that gap gets exploited even when every individual number the eval suite produces is accurate.</li>
</ul>
</div>

---

## Part 3: The ferrovia Failure — An Aggregate Number That Hid the Only Regression That Mattered

### The setup

`ferrovia` runs a content-moderation model, fine-tuned on top of a base LLM, that classifies user-submitted content into six policy categories. The current production champion is `v13`. A new candidate, `v14`, is trained on an updated dataset with more recent policy-violation examples — a legitimate, well-motivated retraining, not a careless one. Before promotion, `v14` runs through `ferrovia`'s automated eval suite against the same held-out test set as `v13`, and the suite reports one blended, aggregate accuracy number for each version: `v14` scores 94.2%, `v13` scores 92.1%. On the number that actually gates promotion, `v14` is a clear, unambiguous win, and it gets promoted.

<div class="real-world">
<span class="label">ferrovia: 94.2% beat 92.1%, and the aggregate was still wrong</span>
The eval suite's six categories cover different slices of moderation volume: spam, harassment, hate speech, graphic violence, adult content, and a low-volume, high-stakes category called self-harm-adjacent content — material that should be flagged for urgent human review, not silently classified as benign. `v14` genuinely improved on five of the six categories, driven mostly by strong gains on spam and harassment, the two highest-volume categories in the eval set. On the sixth category, self-harm-adjacent content, `v14` regressed hard: recall dropped from 88% under `v13` to 61% under `v14`. Because self-harm-adjacent content is only about 3% of the eval set's total volume, that regression barely moves the blended aggregate number at all — the gains on spam and harassment mathematically swamp it, and 94.2% vs. 92.1% is the honest, correctly-computed aggregate of genuinely mixed underlying results.<br><br>
`v14` ships. For 9 days, nobody notices, because nobody is looking at per-category numbers in production — the aggregate said "better," and the aggregate is what the gate checked. Moderator escalation volume for self-harm-adjacent content climbs quietly at first, then sharply, as more and more content that should have triggered urgent human review gets silently classified as benign instead. By day 9, the escalation pattern is unmistakable, and someone finally pulls per-category eval numbers instead of the aggregate — at which point the 88%-to-61% recall collapse is immediately, obviously visible. `ferrovia` rolls back to `v13`. Because `v13` was still registered and warm as the prior champion — Session 12.1's registry discipline, not improvised after the fact — the rollback itself takes 11 minutes. The 9 days of ambient harm before anyone looked at the right number is the actual cost of this incident; the 11-minute rollback is what happens once someone finally does.
</div>

### Naming the failure mode — this curriculum has built it before

This is not a new shape of mistake; it's the same failure mode this curriculum has named twice already, now showing up at fine-tune eval-gate time specifically. Week 10's observability argument was that a single blended metric across services hides which specific service is actually in trouble — you need a per-service breakdown, not one number, to know where to look. Session 11.6's cost argument was the same shape applied to FinOps: a team's total cloud spend can look flat or improving while one specific service inside that team is quietly blowing its budget, invisible until someone breaks the total down per-service. `ferrovia`'s eval gate is the exact same structural mistake, just applied to model evaluation: **an aggregate number, by construction, cannot distinguish "broadly better" from "much better on the easy majority, catastrophically worse on a small, high-stakes minority."** Both produce the same aggregate. Only one of them is safe to ship.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>v14's aggregate (94.2% vs. v13's 92.1%) was an honest, correctly-computed number — the failure wasn't a calculation bug, it was that a single blended number structurally cannot show a severe regression on a low-volume category.</li>
<li>Self-harm-adjacent recall dropped from 88% to 61%, invisible in the aggregate because that category is ~3% of the eval set's volume — swamped by real gains on high-volume categories like spam.</li>
<li>This is the same "aggregation hides detail" failure mode as Week 10's per-service observability breakdown and Session 11.6's per-service cost breakdown — now happening specifically at the fine-tune promotion decision, and it went undetected for 9 days before an 11-minute rollback fixed it.</li>
</ul>
</div>

---

## Part 4: Designing a Gate Policy That Would Have Caught It

### Per-category tolerances, and a critical-category designation

The fix is not "look at more numbers sometimes" — it's the same lesson Session 11.1 taught about blocking policy: a gate has to encode the rule mechanically, or it doesn't reliably run under pressure. A real gate policy needs, at minimum, a **non-critical tolerance** — how much any individual category is allowed to regress before it blocks promotion, even if the aggregate improves — and a much tighter **critical-category tolerance** for categories flagged as high-stakes, where even a small regression should block regardless of how good the rest of the suite looks. Self-harm-adjacent content is exactly the kind of category that needs the `critical` flag: low volume, so it can never move an aggregate by much, and high stakes, so a regression there causes real harm long before volume-driven metrics would ever surface it.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">what-the-gate-should-have-checked.txt</span>
</div>
<pre><code>v14 vs v13, per category:
  spam                    : improved
  harassment              : improved
  hate-speech             : flat
  graphic-violence        : flat
  adult-content           : improved
  self-harm-adjacent (CRITICAL): 88% -> 61% recall  (-27 points)

Aggregate accuracy: 92.1% -> 94.2%  (+2.1 points, looks like a clear win)

Naive gate (aggregate-only):   PROMOTE   <- what actually happened
Correct gate (critical-aware): ROLLBACK_CANDIDATE
  reason: self-harm-adjacent is flagged critical; -27 points recall
  exceeds max_regression_pct_critical by a wide margin. This blocks
  regardless of the +2.1 point aggregate improvement -- critical-category
  regression is checked BEFORE the aggregate is even consulted.</code></pre>
</div>

### Rule ordering: critical-category regression blocks first, aggregate improvement never overrides it

The ordering matters exactly as much as it did in Session 11.1's blocking policy: a gate that checks the aggregate first and only "also" looks at critical categories will, under real pressure to ship, end up treating a critical regression as a tiebreaker instead of a hard stop. The correct order is the reverse — check every critical category for regression beyond its tight tolerance first, and if any critical category fails, the verdict is decided right there; the aggregate number, however good, never gets a vote once a critical-category regression has been found. This is deliberately the same mechanical discipline as Session 11.1's "always-block categories checked before anything else" rule for secrets: a structural exception that isn't allowed to be argued away by a good-looking number anywhere else in the report.

### Rollback that's cheap because it was planned before promotion, not improvised after

The other half of the fix is designing rollback as a first-class part of the promotion decision, not a scramble that happens after an incident. Every promotion should keep the prior champion **registered and warm** — Session 12.1's registry discipline again, this time applied to the model that's about to stop being the champion, not just the one that's about to become it. `ferrovia`'s 11-minute rollback wasn't luck: it was "promote the previously registered version," a single, pre-defined, already-tested operation, instead of "reconstruct v13 from training logs and hope the checkpoint still exists somewhere." This is also exactly the deployment-side complement to this chapter's eval gate: Session 8.5's progressive delivery for models — canary rollout, shadow testing — is what limits blast radius *during* rollout even after a candidate clears the gate, so that a regression the gate didn't catch (gates are never perfect) still only affects a small slice of traffic before anyone notices, rather than 100% of production for 9 days the way `ferrovia`'s incident did. A pre-promotion eval gate and a post-promotion canary are not redundant — they catch different classes of failure, at different points, and a mature pipeline runs both.

<div class="what-is">
<span class="label">What is... "critical" in a gate policy, precisely?</span>
A category or suite is marked critical not because it's the highest-volume or most-often-tested slice of the eval set, but because a regression there causes disproportionate harm even at low volume — the self-harm-adjacent category is the textbook case: 3% of eval volume, but a missed flag has consequences no amount of spam-classification improvement offsets. Marking something critical means its regression tolerance is tight (often near-zero) and its check runs before the aggregate is even consulted, specifically so that volume-driven metrics can never mathematically bury it the way they buried it for `ferrovia`.
</div>

<details class="go-deeper">
<summary>Go Deeper: why not just weight the aggregate so self-harm-adjacent counts for more?</summary>
<p>
Because a re-weighted aggregate is still one number, and one number still can't distinguish "this specific category regressed" from "the weighted blend happens to be flat." You could pick weights that would have caught this specific incident and still be blind to the next one, where a different low-volume category regresses instead — every re-weighting scheme is a bet on which category will matter next time. A per-category check with an explicit critical flag doesn't require guessing the right weights in advance: it checks every category's own delta against its own tolerance, independently, so a regression anywhere in a critical category gets caught regardless of how any blending scheme would have treated it. This is the same reason Week 10's fix wasn't "a cleverer weighted average across services" — it was per-service visibility. Blending harder is not the fix for a blending problem.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A real gate policy needs per-category regression tolerances plus a tighter, near-zero tolerance for categories explicitly flagged critical — low-volume, high-stakes categories that an aggregate can never surface on its own.</li>
<li>Critical-category regression must be checked before the aggregate is even consulted, and a passing aggregate never overrides a critical-category failure — the same rule-ordering discipline Session 11.1 used for secrets as an always-block exception.</li>
<li>Cheap rollback comes from keeping the prior champion registered and warm at every promotion (Session 12.1's discipline) — ferrovia's 11-minute rollback was a pre-planned operation, not an improvisation, and it's the complement to Session 8.5's canary rollout, which limits blast radius for regressions the gate itself misses.</li>
</ul>
</div>

---

## Points to Remember

- **A fine-tuned model is four independently-versioned inputs, not one artifact** — dataset version, base model version, hyperparameters, and checkpoint, all captured in Session 12.1's registry so diagnosis after a regression doesn't start from zero.
- **The eval gate must be a blocking, automated pipeline stage, not an advisory dashboard** — the same blocking-vs-advisory distinction Session 11.1 built for security findings, and the same idea Session 3.4 applied one lifecycle stage earlier for CI-for-ML.
- **ferrovia's v14 beat v13 on aggregate accuracy (94.2% vs. 92.1%) while self-harm-adjacent recall collapsed from 88% to 61%** — an honest aggregate number that structurally could not surface a severe regression on a ~3%-of-volume category.
- **This is the same "aggregation hides detail" failure mode as Week 10's per-service observability and Session 11.6's per-service cost breakdown** — now happening specifically at fine-tune promotion time.
- **The regression went undetected for 9 days; the rollback, once triggered, took 11 minutes** — because v13 stayed registered and warm as the prior champion, per Session 12.1's discipline.
- **A working gate policy checks critical-category regression first, with a near-tight tolerance, before the aggregate is even consulted** — a passing aggregate never overrides a critical-category failure.
- **A pre-promotion eval gate and Session 8.5's post-promotion canary rollout are complements, not redundant** — the gate blocks what it can detect before shipping; the canary limits blast radius for what the gate misses.

---

## Quick Check: Fill in the Blanks

1. A fine-tuning pipeline must version the dataset, the base model, the __________, and the resulting checkpoint — not just "the model" as one opaque unit.
2. An eval gate must be __________, meaning the pipeline is mechanically prevented from promoting a candidate that fails it — not an advisory number a human might or might not act on.
3. In the ferrovia incident, v14's aggregate accuracy was 94.2% versus v13's __________%.
4. The category that regressed, self-harm-adjacent content, saw recall drop from 88% to __________%.
5. That regression was invisible in the aggregate because the category was only about __________% of the eval set's volume.
6. The regression went undetected for __________ days before moderator escalation volume made it impossible to miss.
7. Once triggered, the rollback to v13 took only __________ minutes, because v13 had stayed registered as the prior champion.
8. A working gate policy checks __________-category regressions first, before the aggregate is even consulted, and a passing aggregate never overrides that check.

**Answers:** 1. hyperparameters — 2. blocking (or automated) — 3. 92.1 — 4. 61 — 5. 3 — 6. 9 — 7. 11 — 8. critical

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-12/session-12.3-quiz.md`](../../assessments/quizzes/week-12/session-12.3-quiz.md) · Answer key: [`assessments/answer-keys/week-12/session-12.3-quiz-answers.md`](../../assessments/answer-keys/week-12/session-12.3-quiz-answers.md)

Interview-style questions for this topic:

1. *"Why isn't 'the model' a sufficient unit of versioning for a fine-tuning pipeline? What four things does it actually decompose into?"*
2. *"Explain the difference between an eval gate and an eval dashboard, and why that difference is the entire point of this session."*
3. *"Walk through the ferrovia incident: how did a candidate model with a better aggregate score end up causing real harm in production, and what specifically hid the regression from the eval gate?"*
4. *"Design a gate policy that would have caught ferrovia's regression, including how critical-category checks should be ordered relative to the aggregate check."*
5. *"Why does a pre-promotion eval gate not make Session 8.5's canary rollout redundant, and vice versa?"*

---

## Core path — guided activity

**Build a fine-tune promotion gate.** You'll write a small Python script that takes `eval_results.json` — a candidate (`v14`) vs. champion (`v13`) comparison across six named categories — and `gate_policy.json` — a tolerance policy with a critical-category designation — and decides whether the candidate should be `PROMOTE`d, put on `HOLD`, or `ROLLBACK_CANDIDATE`, applying rules in the order that would have actually caught ferrovia's mistake. Full instructions: [`codebase/exercises/week-12/session-12.3/`](../../codebase/exercises/week-12/session-12.3/).

## Pro path — extended challenge

You'll design a **fine-tuning release pipeline across ferrovia's full model portfolio**, post-incident: given a baseline of several models with different release cadences and different critical-subcategory exposure, decide which models need per-category critical-tolerance gates versus a simpler aggregate-only gate, a canary rollout percentage/duration policy bridging to Session 8.5, and a rollback runbook. Full instructions: [`chapters/session-12-3-fine-tuning-pipelines-in-production/project/index.html`](../../chapters/session-12-3-fine-tuning-pipelines-in-production/project/index.html).

## What's next

Session 12.4 — **Evaluation Pipelines as Infrastructure** — takes the eval gate this session applied to one specific decision (fine-tune promotion) and goes deep on evaluation as a general discipline: building eval suites, choosing metrics, managing eval-set drift, and treating evaluation itself as infrastructure that needs the same engineering rigor as the model it's evaluating.
