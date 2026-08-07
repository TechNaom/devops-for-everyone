# Session 12.4: Evaluation Pipelines as Infrastructure

**Week:** 12 — MLOps/LLMOps Deep Dive
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 12.3 told the story of `ferrovia`'s eval gate — an automated, blocking pipeline stage that compared a fine-tuned candidate against the current champion and decided, mechanically, whether promotion was allowed. That chapter was deliberately narrow: one specific, high-stakes decision (should this candidate replace this champion), one specific failure mode (an aggregate metric burying a critical-category regression). This chapter generalizes the argument underneath it. An eval gate is only as good as the eval suite feeding it, and an eval suite is itself an artifact — something built at a point in time, against a specific understanding of what the product does, that can go stale exactly the way any other artifact goes stale. Most teams don't think of "the eval suite" this way. They think of it the way `north-relay` thought of theirs: a golden set an engineer built once, that gets run by hand before each release, that nobody owns the job of keeping current. This chapter argues that an eval suite treated that way — unautomated, unversioned, and never checked against whether it still represents what the product actually does — isn't meaningfully different from having no eval at all. It just *feels* like due diligence, which is arguably worse, because it's due diligence nobody questions until it's already failed.

---

## Part 1: What "Eval as Infrastructure" Actually Means

### The notebook-eval failure pattern

`north-relay` builds an AI email-drafting assistant. Before this incident, evaluation worked like this: an engineer named Priya runs a notebook against a golden set of 80 example prompts before each release, reads through the model's outputs by eye, and posts a thumbs-up in the team's Slack channel. This is not a strawman — it is how a large fraction of teams running an LLM-backed product actually do evaluation today, and on the surface it looks like reasonable diligence: there's a fixed test set, there's a human reviewing outputs, there's a go/no-go signal before release. The problem isn't that Priya is careless. The problem is that every property this process has is a property of *a person*, not a property of *the system* — it runs when Priya remembers to run it, it catches whatever Priya happens to notice by eye, and it reflects whatever the golden set happened to cover the day it was built, with no mechanism forcing anyone to ask whether that coverage is still accurate.

<div class="what-is">
<span class="label">What is... "eval as infrastructure," precisely?</span>
Eval as infrastructure means the evaluation step has the same three properties any other piece of production infrastructure is expected to have: it runs automatically, not by someone remembering to trigger it; it's reproducible, meaning the same candidate evaluated twice against the same golden set produces the same verdict, not a verdict that depends on which day, which engineer, or which mood the reviewer was in; and it's versioned, meaning the golden set, the scoring method, and the pass/fail thresholds are all tracked artifacts with a history, exactly like application code, not a spreadsheet or notebook that quietly changes underneath the pipeline with no record of when or why. A notebook Priya runs by hand has none of these properties by default — it is eval as a manual ritual, not eval as infrastructure.
</div>

### Automation: the gate has to run on every candidate, not on remembering to run it

The first property — automation — is the most basic and the most often skipped. An eval that runs "before each release, when someone remembers" is not a gate at all; it's an optional step that a busy engineer, under deadline pressure, can reasonably skip once and quietly start skipping as a habit. Session 12.3 made this exact argument for the fine-tune promotion decision specifically: the difference between a **blocking, automated gate** and an **advisory dashboard** is the entire point, because a blocking gate is mechanically incapable of being skipped, while an advisory number is only as reliable as the discipline of whoever's supposed to read it. This chapter makes the same argument one level up: it isn't just the fine-tune promotion decision that needs a blocking gate, it's *every* candidate release of *any* AI-backed feature — a prompt change, a model swap, a retrieval-index update — that should be blocked from shipping until it clears an automated eval run, the same way Session 3.4 required CI checks to pass before a code change could merge and Session 12.3 required the eval gate to pass before a fine-tuned candidate could become champion.

### Reproducibility: the same test, run twice, must mean the same thing

Automation alone isn't enough if the eval itself isn't reproducible. Session 3.3 named this exact problem for traditional software testing: a **flaky test** — one that produces different results across runs with no change to the code under test — teaches an engineering organization to stop trusting its own CI pipeline, which is exactly the condition under which a real failure slips through unnoticed. An eval suite has the identical failure mode, arguably worse, because LLM outputs are non-deterministic by default and a scoring method that isn't pinned down (a different judge model, a different prompt template for the judge, a different sampling temperature between runs) can make the same candidate model score differently on the same golden set on two different days, for reasons that have nothing to do with whether the candidate actually got better or worse. Reproducibility means: same golden set, same scoring method, same thresholds, every time — pinned and versioned like code, not regenerated ad hoc for each release.

<div class="real-world">
<span class="label">A "passing" eval that meant nothing</span>
A team evaluates a candidate model against their golden set using an LLM-as-judge scoring approach, with the judge model's prompt template stored as a loose string in whichever engineer's local notebook happened to run the eval that week. Two engineers, evaluating the same candidate against the same golden set in the same week, get judge-model scores that differ by 6 percentage points — enough to flip a borderline candidate from "pass" to "fail" depending purely on whose slightly-different judge prompt happened to run. Neither engineer did anything wrong by their own process; neither process was pinned to a single, versioned, shared definition of "how this eval actually scores an output." The team spends two days debugging what looks like a model regression before discovering the entire discrepancy was in the unversioned judge prompt, not the model. This is what non-reproducible eval infrastructure costs even when nobody makes an obvious mistake — the eval itself becomes an unreliable measuring instrument, and unreliable measuring instruments produce false alarms and false confidence in roughly equal, unpredictable measure.
</div>

### Versioning: the golden set is an artifact, not a fixture

The third property, versioning, is what the rest of this chapter is really about. An eval suite's golden set — its example prompts, its expected characteristics, its scoring rubric — is not a fixture you build once and leave alone. It's a claim about what "correct behavior" looks like for a product that keeps changing underneath it. Treating the golden set as a static, unversioned file that nobody explicitly owns is where `north-relay`'s incident actually starts, and Part 2 goes deep on exactly why.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Eval as infrastructure means three properties: automated (runs on every candidate, not when someone remembers), reproducible (same golden set, same scoring method, same thresholds every time), and versioned (the golden set and scoring logic are tracked artifacts with a history, like code).</li>
<li>Session 12.3's blocking-vs-advisory distinction for the fine-tune promotion gate generalizes to every candidate release of any AI-backed feature, not just fine-tunes.</li>
<li>An eval suite with a non-reproducible scoring method has Session 3.3's flaky-test problem — it teaches a team not to trust its own eval results, the exact condition under which a real regression slips through.</li>
<li>A golden set is a claim about correct behavior, not a fixture — and a product that keeps changing underneath a static golden set is exactly the setup Part 2 and Part 3 walk through.</li>
</ul>
</div>

---

## Part 2: Golden-Set Staleness as Its Own Operational Risk

### A perfectly-run eval can still be measuring the wrong thing

Here is the distinction this chapter needs to land clearly: an eval suite can be automated, reproducible, correctly scored, and still be worthless, if the golden set it's running no longer represents what the product actually does. This is a different failure from a model regression. A model regression is the candidate getting worse at a task the eval suite tests. Golden-set staleness is the eval suite no longer testing a task the product actually performs — the eval can run flawlessly, report a clean pass, and be structurally incapable of catching a real regression, because the regression happened somewhere the golden set never looks.

<div class="what-is">
<span class="label">What is... golden-set staleness, precisely?</span>
Golden-set staleness is the gap between what a golden set's examples cover and what the product's current surface area actually is. It has two distinct shapes. The first is age-based: a golden set that was accurate when built can drift out of date simply because the product changed around it — new features, new user behaviors, new edge cases the original examples never anticipated. The second, sharper shape is coverage-based: a product ships an entirely new feature, and the golden set — however fresh its existing examples still are — has zero representative examples of that feature at all, meaning the eval suite isn't stale so much as structurally blind to an entire surface of the product. Both are staleness. The second is more dangerous, because it produces a clean, confident "pass" on every category the golden set actually tests, with no signal whatsoever that an entire category is missing.
</div>

### Why this is a separate risk from "did the model get worse"

A team that only thinks about eval risk as "might the candidate model score worse than the champion" is missing half the picture. The golden set itself can be the broken component, independent of anything about the specific candidate being evaluated. This is worth stating plainly because it changes what has to be monitored: it isn't enough to watch pass rates over time and assume a stable, high pass rate means the product is healthy. A stable, high pass rate on a golden set that stopped representing the product months ago is not evidence of health — it's evidence that the eval suite has quietly become decorative.

### The direct parallel to Session 11.6's unattributed-spend pattern

Session 11.6 named a version of this exact structural problem in the cost domain: a shared GPU cluster's spend that couldn't be traced to any specific team wasn't treated as its own first-class finding — it was absorbed as "an unexplained anomaly" and the underlying gap never got fixed, so the same untraceable spike recurred the following month. The mistake wasn't a bad technical fix for the first incident; it was that nobody flagged the *absence of attribution itself* as a problem worth fixing, separate from whatever specific job caused that particular spike. Golden-set staleness deserves the exact same treatment: a golden set older than some defined threshold, or a shipped product feature with zero representative examples in the golden set, needs to be treated as its own first-class flag — a finding in its own right, surfaced automatically, not a fact someone might notice if they happen to think to check. An eval pipeline that only reports pass/fail on the examples it has, with no automated check on whether those examples still represent the product, has the same blind spot Session 11.6's unattributed-cluster spend had: a real gap that's structurally invisible to the exact system that's supposed to be watching for problems.

<div class="real-world">
<span class="label">Clean on paper, blind in practice</span>
A customer-support AI assistant's golden set was built to cover ticket triage and short reply drafting. Eight months later, the product has shipped three new capabilities on top of the same underlying model — sentiment-aware escalation routing, multi-language reply drafting, and a summarization feature for long ticket threads — and the golden set still contains only triage and short-reply examples. Every release in those eight months has shown a clean, passing eval report. Nothing in that report is false: the model genuinely continues to perform well on triage and short-reply drafting. But three entire product capabilities, representing a large and growing share of real usage, have never been evaluated by anything more rigorous than whatever ad hoc manual spot-checking individual engineers happened to do on their own initiative. The eval suite's clean pass rate and the product's actual quality have quietly stopped being the same number, and nothing in the pipeline itself would ever surface that gap — it takes a person independently noticing, which is precisely the failure mode Part 1 argued automation exists to remove.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Golden-set staleness is a separate risk from model regression — an eval can run flawlessly and still be measuring the wrong thing if its examples no longer represent the product's current surface.</li>
<li>Staleness has two shapes: age-based drift (examples that were accurate once but the product moved) and coverage-based blindness (a shipped feature with zero representative examples at all) — coverage gaps are more dangerous because they produce a clean pass with no signal anything is missing.</li>
<li>A stable, high pass rate is not evidence of product health by itself — it can just as easily be evidence the golden set stopped representing the product months ago.</li>
<li>Session 11.6's unattributed-spend pattern applies directly: golden-set staleness needs to be an automatically-surfaced, first-class flag — not a fact someone might happen to notice — or it recurs indefinitely, the same way the unattributed cluster spike did.</li>
</ul>
</div>

---

## Part 3: The `north-relay` Failure, in Full

### The setup

`north-relay`'s golden set had 80 example prompts, and it was last updated 152 days — a little over five months — before the incident that follows. At the time it was built, that coverage was accurate: the product's AI assistant did one thing, drafting short email replies, and the golden set's 80 examples represented that surface reasonably well. Evaluation ran the way Part 1 described — Priya, a notebook, a thumbs-up in Slack — and for the product `north-relay` had at the time, that process, while fragile, hadn't yet been tested against a change big enough to expose the fragility.

### The feature that shipped, and the gap nobody owned

Eleven weeks (77 days) before the incident, `north-relay` shipped a major new capability: drafting long-form outbound sales sequences — multi-email, longer context, a materially different tone requirement than a short reply draft. This was a real, deliberate, well-considered product decision, not a careless one. What didn't happen alongside it was any update to the golden set. Nobody decided this on purpose; updating the golden set simply wasn't anyone's defined job. It was the kind of task that was obviously someone's responsibility in the abstract and nobody's responsibility in particular, so it sat on an implicit "Priya will get to it eventually" list that never got acted on. For the full eleven weeks between the feature shipping and the incident that follows, the golden set was already stale relative to the product it was supposed to represent — this is Part 2's coverage-based staleness, concretely: not examples that aged, but an entire feature that came in after the golden set was built, with zero representative coverage.

### The release, and what the golden set could and couldn't see

A model update ships that measurably improves short-reply quality — the golden set, cleanly and honestly, says so, because that's the surface it actually tests. On the metric that gates the release, the update is an unambiguous win. What the golden set cannot see, because it contains no long-form sequence examples at all, is that the same model update silently degrades long-form sequence quality. This is not a case of the eval suite running badly or scoring incorrectly. Every number the golden set produced was accurate. The regression was invisible for a reason no amount of care in *running* the eval could have fixed: the eval simply didn't test the surface where the regression happened.

<div class="what-is">
<span class="label">What is... a coverage gap versus a scoring error, precisely?</span>
A scoring error is the eval suite testing the right thing and getting the number wrong — a broken metric, a bad judge prompt, a flaky score. A coverage gap is the eval suite testing the wrong thing entirely, or not testing something at all, while scoring everything it does test correctly. `north-relay`'s incident is a pure coverage gap: nothing about the eval's arithmetic or scoring logic was broken. The 80-example golden set produced a completely honest, completely accurate report about short-reply quality, and said nothing whatsoever — not a false positive, not a false negative, literally nothing — about long-form sequence quality, because it had no way to.
</div>

### The two weeks it took to notice, and the numbers

The release ships. For two weeks, nothing in `north-relay`'s eval pipeline signals a problem, because nothing in the eval pipeline is looking at the surface that broke. The regression surfaces the way regressions surface when there's no automated signal watching for them: through customers. Customer-reported "the AI drafted something incoherent" tickets, specifically clustered on the long-form sequence feature, climb from a baseline of 4 per week to 37 per week during the two-week window before the pattern gets noticed and the release gets rolled back — roughly a 9x spike, concentrated entirely on a product surface the golden set had never once tested, before or after the feature shipped.

<div class="real-world">
<span class="label">The full `north-relay` timeline</span>
Golden set built: 80 examples, covering short-reply drafting only. 152 days before the incident: last (and only) update to the golden set. 77 days (11 weeks) before the incident: long-form sales-sequence drafting ships, with zero golden-set examples added to cover it — the golden set is now stale relative to the product for the next eleven straight weeks. Day 0 of the incident window: a model update ships that improves short-reply quality (golden set: correctly says so) and silently degrades long-form sequence quality (golden set: says nothing, because it can't). Days 1–14: customer-reported incoherence tickets on long-form drafts climb from a 4/week baseline to 37/week. Day 14: the pattern is finally noticed, not by the eval pipeline, but by whoever first connects the ticket spike to the recent release; the update is rolled back. At no point in this timeline did the eval pipeline produce a single incorrect number. Every failure here is a coverage failure, not a scoring failure — which is exactly why "the eval passed" and "the release was safe" turned out not to be the same claim.
</div>

### Why this wasn't a bad call by anyone

It's worth being precise about what did and didn't go wrong, because the natural instinct is to look for someone who should have caught it. Priya's manual process wasn't reckless — it was a reasonable-looking process that had simply never been tested against a change of this shape before. The engineers who shipped the long-form feature made a good, deliberate product decision. Nobody looked at the golden set, judged it was probably fine, and shipped anyway — the actual failure is that no automated check ever forced anyone to look at the golden set's coverage relative to the product at all. This is the structural point Part 2 built toward: the eval pipeline had no mechanism for surfacing "this golden set no longer represents what we ship" as a finding in its own right, so that gap sat invisible for eleven weeks until a model update happened to land on exactly the surface it didn't cover.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>`north-relay`'s golden set (80 examples) was 152 days old at the time of the incident, and the long-form sequence feature had shipped 77 days (11 weeks) earlier with zero golden-set coverage added for it.</li>
<li>The regression was a pure coverage gap, not a scoring error — every number the golden set produced was honest and accurate; it simply never tested the surface where the model silently got worse.</li>
<li>Customer-reported incoherence tickets on long-form drafts spiked from a 4/week baseline to 37/week over the two weeks before the pattern was noticed and the release was rolled back.</li>
<li>Nobody made a bad individual call — the failure was structural: no automated check ever forced anyone to notice the golden set no longer represented the product's actual surface area.</li>
</ul>
</div>

---

## Part 4: Designing Real Eval Infrastructure

Given Parts 1–3, real eval infrastructure has to do four things, and `north-relay`'s incident maps to a specific gap in each one.

### Automated gating — the general version of Session 12.3's fine-tune gate

Session 12.3's eval gate blocked one specific promotion decision: a fine-tuned candidate replacing a production champion. The general version of that same idea applies to every candidate change to an AI-backed feature — a prompt edit, a model swap, a new retrieval index, a fine-tune — none of it should reach production without clearing an automated eval run against a current golden set, mechanically, the same way a blocking CI check prevents a merge. `north-relay`'s process had no gate at all in this sense; it had a step a person was supposed to remember to run and a step a person was supposed to remember to update. Both failure points get removed by the same fix: make the eval run and its pass/fail verdict a mechanical precondition for shipping, not a courtesy.

### A golden-set freshness policy — staleness as a first-class, automated flag

This is the fix that directly targets Part 2 and Part 3's failure mode, and it has to be explicit and automated, not aspirational. A workable policy has two triggers, both checked automatically as part of every pipeline run, not manually reviewed on some ad hoc schedule: **(1) age** — any golden set older than a defined threshold (say, 120 days) is itself flagged as a finding, regardless of how well it currently scores; and **(2) coverage** — any product feature that has shipped since the golden set's last update, with zero representative examples added for it, is itself flagged as a finding, independent of how long ago it shipped, once it's been live past a short grace period. Both triggers matter because they catch the two different shapes of staleness Part 2 named — age-based drift and coverage-based blindness — and `north-relay`'s incident was purely the second kind: the golden set's *existing* 80 examples hadn't necessarily gone stale on their own terms, but an entire feature had shipped with no coverage at all. Treating this as a first-class flag means it shows up in the same pipeline report as a failing test, not as a wiki page someone might check.

<div class="what-is">
<span class="label">What is... a grace period for coverage flags, and why have one?</span>
A grace period (in the exercise spec, 30 days) is the window after a feature ships during which its absence from the golden set isn't yet flagged as blocking. This isn't laxness — it's realism: building a genuinely representative set of golden examples for a brand-new feature takes real time and can't reasonably be demanded on day one of shipping. What the grace period prevents is the opposite failure: a feature that's been live for eleven weeks, the way `north-relay`'s long-form sequence feature was, with still no coverage and no flag raised, which is exactly long enough for a regression to land on it undetected. A grace period says "you have a reasonable window to build coverage" without saying "there's no deadline at all."
</div>

### Human-in-the-loop sampling as a complement, not a replacement

Automated scoring is necessary but not sufficient on its own, for a reason distinct from everything above: some qualities of a model's output — tone appropriateness, whether a long-form sales sequence actually reads as coherent and persuasive rather than just grammatically correct, subtle policy-adjacent judgment calls — are genuinely hard for automated scoring (rule-based or LLM-as-judge) to grade reliably. The fix isn't to fall back to `north-relay`'s old model of a person eyeballing everything by hand instead of automation; it's to keep automated, gating, golden-set-based scoring as the mechanical backbone that runs on every candidate, and add a defined, sampled slice of outputs that a human reviews specifically for the qualities automated scoring is weakest at. This is a complement, not a replacement: automated scoring provides the blocking, reproducible, always-on gate; human sampling provides judgment on a bounded, deliberately-chosen subset that automated scoring can't be trusted to grade alone. Losing either half reintroduces one of this chapter's two failure modes — drop the automation and you're back to a process that depends on someone remembering to run it; drop the human sampling entirely and you lose the ability to catch the specific class of quality problem automated metrics are worst at.

### Where this points next

Real-time eval infrastructure — a pass-rate gate treated with the same rigor as a real SLI/SLO, not a vibe check — is also, later, how a team knows when a model's quality has degraded enough relative to what's currently available to justify retiring it, which is Session 12.5's territory. And Session 12.6's build-day lab includes an eval-gate stage in its pipeline directly, because by that point the eval gate isn't a special add-on anymore — it's just one more stage a real deployment pipeline is expected to have.

<div class="real-world">
<span class="label">Treating the eval pass rate like a real SLO, not a vibe check</span>
Session 10.3 built the discipline of an SLI/SLO/SLA: a specific, measured indicator, an internal target for it, and error-budget math that lets two teams with different risk tolerances have the same conversation using shared numbers instead of unstated assumptions. `north-relay`'s "Priya posts a thumbs-up in Slack" process had none of that — no defined indicator, no threshold, no budget, just a subjective judgment call repeated release after release. Applying Session 10.3's framework here means defining the eval pass rate as a real SLI (e.g., percentage of golden-set examples scoring above a rubric threshold), setting an explicit SLO for it (e.g., 95% pass rate required to promote), and — this is the part `north-relay` was missing entirely — defining a parallel SLI for golden-set freshness itself (percentage of shipped features with representative golden-set coverage, and days since last golden-set update), with its own threshold that also gates promotion. A pass-rate SLO without a freshness SLO alongside it is exactly the gap that let `north-relay`'s release look clean while it wasn't.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Automated gating generalizes Session 12.3's fine-tune promotion gate to every candidate change — prompt edits, model swaps, retrieval-index updates, fine-tunes — none of it should ship without clearing an automated eval run.</li>
<li>A golden-set freshness policy needs two automated triggers: age (older than a defined threshold, e.g. 120 days) and coverage (a shipped feature with zero representative examples, past a grace period, e.g. 30 days) — both surfaced as first-class flags in the same pipeline report as any other failing check.</li>
<li>Human-in-the-loop sampling complements automated scoring for qualities automated grading handles poorly — it doesn't replace the automated, blocking, reproducible gate that has to run on every candidate regardless.</li>
<li>Treating the eval pass rate as a real SLI/SLO (Session 10.3's framework) — with a parallel freshness SLO alongside it, not just a quality SLO — is what `north-relay`'s process never had.</li>
</ul>
</div>

---

## Points to Remember

- **An eval suite is itself an artifact that can drift out of date** — an eval that isn't automated, isn't run on every candidate, and isn't checked for its own staleness is not meaningfully different from having no eval at all; it just feels like due diligence.
- **Eval as infrastructure means three properties**: automated (runs on every candidate, mechanically), reproducible (same golden set, same scoring method, same thresholds every time — Session 3.3's flaky-test discipline applied to eval), and versioned (the golden set and scoring logic are tracked artifacts, like code).
- **Golden-set staleness is a separate risk from model regression** — an eval can run flawlessly and produce a completely honest pass, and still be structurally incapable of catching a real problem, if its examples no longer represent the product's current surface.
- **Staleness has two shapes**: age-based drift and coverage-based blindness (a shipped feature with zero representative examples) — coverage gaps are the more dangerous shape, because they produce a clean pass with zero signal anything is missing.
- **`north-relay`'s golden set (80 examples) was 152 days old**, and its long-form sales-sequence feature had shipped 77 days (11 weeks) earlier with zero golden-set coverage — the eval suite was structurally blind to the exact surface where a model update later regressed.
- **Customer-reported incoherence tickets on the uncovered feature spiked from 4/week to 37/week** over the two weeks before the pattern was noticed — the regression surfaced through customers, not through the eval pipeline, because nothing in the pipeline was watching that surface.
- **Golden-set staleness needs to be a first-class, automatically-surfaced flag**, the same way Session 11.6 argued unattributed spend needed to be a first-class flag rather than an absorbed, silently-recurring anomaly.
- **Automated gating generalizes Session 12.3's fine-tune gate to every candidate change**, and human-in-the-loop sampling complements automated scoring for qualities it's weak at — it doesn't replace the mechanical, blocking gate.

---

## Quick Check: Fill in the Blanks

1. Eval as infrastructure requires three properties: automated, __________, and versioned.
2. A test that produces different results across runs with no change to the code under test is called a __________ test — Session 3.3's version of the same problem an unpinned eval scoring method has.
3. Golden-set staleness has two shapes: age-based drift, and __________-based blindness, where a shipped feature has zero representative examples.
4. `north-relay`'s golden set was __________ examples, last updated __________ days before the incident.
5. The long-form sequence feature had shipped __________ days (11 weeks) before the incident, with zero golden-set coverage added.
6. Customer-reported incoherence tickets on long-form drafts climbed from a __________/week baseline to __________/week during the two-week regression window.
7. A __________ period is the window after a feature ships during which its absence from the golden set isn't yet flagged as blocking.
8. Session 12.3's fine-tune promotion gate is a specific application of this session's general argument for __________ gating across every candidate change.

**Answers:** 1. reproducible — 2. flaky — 3. coverage — 4. 80; 152 — 5. 77 — 6. 4; 37 — 7. grace — 8. automated

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-12/session-12.4-quiz.md`](../../assessments/quizzes/week-12/session-12.4-quiz.md) · Answer key: [`assessments/answer-keys/week-12/session-12.4-quiz-answers.md`](../../assessments/answer-keys/week-12/session-12.4-quiz-answers.md)

Interview-style questions for this topic:

1. *"What does 'eval as infrastructure' actually mean, concretely, versus 'eval as a notebook someone runs by hand'?"*
2. *"Explain golden-set staleness as a risk that's separate from model regression — how can an eval suite be perfectly run and still be measuring the wrong thing?"*
3. *"Walk through the `north-relay` incident: how did a release with a clean, honest eval pass end up causing a real customer-facing regression?"*
4. *"What are the two triggers a golden-set freshness policy needs, and why does the coverage trigger need a grace period?"*
5. *"Where does human-in-the-loop sampling fit alongside automated eval scoring, and what specifically goes wrong if you drop either half?"*

---

## Core path — guided activity

**Build an eval pipeline gate.** You'll write a small Python script that takes `eval_suite_results.json` (a set of golden-set suites, each with an example count, a last-updated date, a pass rate, and the list of product features it covers) and `shipped_features.json` (the product's actual shipped features and ship dates), and produces a combined gate verdict: which suites are failing on pass rate, which golden sets are stale by age, and — the exact `north-relay` gap — which shipped features have no suite covering them at all, past a grace period. Full instructions: [`codebase/exercises/week-12/session-12.4/`](../../codebase/exercises/week-12/session-12.4/).

## Pro path — extended challenge

You'll design **eval infrastructure across `north-relay`'s whole product surface** — not just email drafting, but every AI feature they run. Given a baseline of which features have eval coverage today, how stale each existing golden set is, and how often each feature releases, you'll decide which features need dedicated golden sets built first under limited eval-engineering bandwidth, a golden-set freshness/refresh cadence policy, and where human-in-the-loop sampling should supplement automated scoring versus where automated scoring alone is sufficient. Full instructions: [`chapters/session-12-4-evaluation-pipelines-as-infrastructure/project/index.html`](../../chapters/session-12-4-evaluation-pipelines-as-infrastructure/project/index.html).

## What's next

Session 12.5 — **Model Retirement & Deprecation** — picks up where this chapter's eval infrastructure leaves off: the same eval signal that gates a promotion is also what tells a team when a model's quality has degraded enough, relative to what's now available, to justify retiring it — and retiring a model safely, it turns out, is not the same operation as deleting a file.
