# Session 3.4: CI for Machine Learning

**Week:** 3 — Continuous Integration
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 1.4 established a problem and left it deliberately unresolved: ML/AI systems break the "same input, same output" assumption that traditional CI test assertions rest on, and their behavior depends on data as much as on code — data that doesn't live in a repository, doesn't show up in a pull request diff, and doesn't get pinned in a lockfile the way a library dependency does. That chapter promised this session would build out the actual mechanics of running evaluation as a CI gate. This is that session. Sessions 3.1 through 3.3 built the muscle you're about to reuse: 3.1 established that CI's real product is a fast, trustworthy feedback loop; 3.2 covered pipeline stages and artifact management; 3.3 covered testing automation and the discipline of not tolerating flaky tests. Nothing about those lessons gets thrown out here — a CI pipeline for an ML component still has stages, still produces artifacts, still needs to be fast and trustworthy. What changes is what "passing" means, and what has to be checked before code merges: not just "does the code do what the code is supposed to do," but "does the model or prompt still produce acceptable results on data that represents the real problem," and "can we actually reproduce the run that produced this result if we need to."

---

## Part 1: Data Versioning — Training Data as a Tracked Artifact

### The core claim

A model's behavior is a function of its training data every bit as much as it's a function of its code. Two runs of the exact same training script, pointed at two different snapshots of a dataset, can produce two models with meaningfully different behavior — different accuracy, different failure modes, different biases — despite an identical `git diff` on the code. This means "which version of the code produced this model" is only half the provenance question. The other half, "which exact data trained or evaluated this model," has to be tracked with the same rigor, or two problems become unanswerable: you can't reproduce a past result, because you don't know what data to point the training script at again; and you can't diagnose a regression, because when a newly trained model performs worse, you have no way to tell whether the code changed, the data changed, or both.

### What "tracking data like code" actually looks like in practice

The naive version of data versioning is "the data lives in a shared drive or bucket, and we know roughly when it was updated." That is not data versioning — it's data *location*. It answers "where is the data" but not "which exact bytes trained this specific model," and a shared drive that gets new files dropped into it continuously has no notion of a stable snapshot at all. Real practice ties a **data version** — usually a content hash or an explicit version tag — to each training or evaluation run, the same way a commit SHA is tied to a build. Concretely, this looks like:

- **Content-addressable or hash-based versioning.** A dataset snapshot gets a hash computed over its contents (or a hash-based pointer stored in a manifest file), so "dataset version `a1b2c3d`" is a specific, immutable, byte-identical thing forever — not "whatever was in the folder on March 3rd." Tools built specifically for this exist and are widely used in the field — data version control tooling that works alongside Git, tracking large data files by reference (a small pointer file lives in the code repo; the actual data lives in object storage) is the common pattern, conceptually similar to how Git LFS handles large binaries, but purpose-built for ML datasets and pipelines.
- **A training run records its data version as metadata**, alongside the code commit SHA, the same way a build artifact records the commit it was built from. A model artifact without a recorded data version is exactly as unreproducible as a compiled binary with no recorded source commit — you have the output, but not the recipe.
- **Evaluation datasets get versioned too, not just training data.** A "golden dataset" that quietly changes over time — someone adds a few examples, someone else removes a stale one — without a version number attached makes historical evaluation scores meaningless to compare against each other, because you'd be comparing scores computed against two different tests.

The point isn't bureaucratic thoroughness for its own sake. It's that "why did this model's behavior change" needs an answer, and if data isn't versioned, half of the possible answers are permanently invisible to you.

---

## Part 2: Model Validation Gates — Replacing Exact-Match Assertions with Threshold Checks

### Same job as a failing unit test, different shape of check

Session 1.4 named the destination without building it: since ML/AI output legitimately varies, an evaluation needs "did it stay within an acceptable range" instead of "did it match exactly." A **model validation gate** is the CI-pipeline embodiment of that idea — a pipeline stage that runs a candidate model or prompt against a fixed, held-out **golden evaluation dataset**, computes one or more metrics (accuracy, F1 score, a similarity score, a pass rate on required-content checks — whatever's appropriate to the task), and blocks the merge or promotion if those metrics fall outside an acceptable range. This does exactly the job a failing unit test does in ordinary CI — it stops a bad change from reaching production — using a different comparison than string equality.

### What a threshold gate looks like concretely

The mechanics matter more than the abstraction. A real gate typically checks two distinct conditions, not just one:

1. **An absolute floor.** "Accuracy on the golden set must be at least 75%." This catches a candidate that's simply bad in isolation, regardless of history — a first training run, a badly-written prompt, a broken preprocessing step.
2. **A regression check against the current production baseline.** "Accuracy on the golden set must not regress by more than 2 percentage points from the model currently in production." This is the check that actually protects against slow erosion: a candidate can clear the absolute floor comfortably and still represent a real step backward from what's already live, and a floor alone would wave it through.

Both checks matter, and they catch different failures. A model at 74% accuracy fails the floor even if it's a slight improvement over a struggling production model at 73%. A model at 92% accuracy sails past a 75% floor while representing a two-point regression from a production model sitting at 95% — and the floor alone would happily merge it. Real gates check both, and treat either failure as a hard stop, exactly like a failing test in an ordinary pipeline: the merge doesn't happen, the promotion doesn't happen, and a human has to look at what changed before proceeding.

### Why the golden dataset itself has to stay stable during this check

This is where data versioning from Part 1 and validation gates from this part connect directly: a validation gate is only meaningful if the golden dataset it evaluates against is a pinned, versioned artifact, not something that silently drifts between runs. If the golden dataset itself changes between the run that produced the "baseline: 85%" number and the run being gated today, a regression check is comparing two different tests and calling the result a like-for-like comparison. This is exactly the kind of golden-dataset staleness Session 1.4's worked scenario surfaced as a real-world failure mode — and it's precisely why the golden set needs its own tracked version, refreshed deliberately on a schedule or a trigger, not silently.

---

## Part 3: Reproducible Training Runs — and the Honest Limits of Reproducibility

### "It trained a good model once" is not an engineering result

A training run that happened to produce a good model one time is closer to an anecdote than to an engineering artifact, unless it can be re-executed and produce a comparable result. Reproducibility here means three things pinned together, the same way a deploy pins a container image: the exact library and framework versions used (a training script run against a different version of a numerical or ML library can produce measurably different results, even unchanged in every other respect); the training data version, from Part 1; and, where feasible, a fixed random seed for anything relying on randomness — weight initialization, data shuffling, dropout, train/validation splitting.

### Being honest about what a fixed seed does and doesn't buy you

It's worth naming directly, rather than overpromising: pinning a random seed does not guarantee bit-for-bit identical results across every re-run, and claiming it does is a real, common misunderstanding worth correcting rather than repeating. Some sources of non-determinism survive a fixed seed intact. GPU floating-point operations, in particular, are a well-known limitation — certain parallel reduction operations (summing across many GPU cores) can complete in a different order from run to run depending on hardware scheduling, and floating-point addition is not strictly associative, so a different order of operations can produce a tiny but real difference in the final result. Certain other parallelized operations carry the same caveat. None of this means reproducibility work is pointless — a well-pinned training run (code, data, library versions, seed) will produce results that are extremely close and functionally equivalent for almost any practical purpose, and dramatically more comparable than an unpinned one. It means the honest target is "re-running this should get you a model with comparable performance and behavior," not "re-running this will get you the identical model, byte for byte." A team that promises the second and gets asked to prove it during an incident review is going to have a bad afternoon.

### Why this belongs in CI, not just in a training notebook

The practical consequence for a CI pipeline: a training stage should record everything needed to attempt a re-run — the pinned library versions (a lockfile-equivalent for the training environment), the data version, and the seed used — as metadata attached to the resulting model artifact, the same way a build records its source commit. Without that metadata, "let's retrain and see if we get the same thing" is not a question anyone can actually answer six months later.

---

## Part 4: Putting It Together — A CI Pipeline for a Small ML Component

Take a concrete, small example: a support-ticket priority classifier — given a ticket's text, decide whether it's `urgent` or `normal`. Whether the "model" behind this is an actual trained classifier or a prompt sent to an LLM, the CI pipeline around it has the same shape, and it's worth walking through stage by stage:

1. **Data version check.** Before anything else runs, the pipeline verifies the golden evaluation dataset referenced by this run resolves to a known, pinned version — not "whatever's currently in the shared location." If the dataset version is missing or unresolvable, the pipeline fails immediately, before spending any time on training or evaluation. This is a cheap, fast check placed first deliberately, the same instinct Session 3.1 covered: fail fast on the cheapest possible check before running expensive ones.
2. **Train, or skip training if using a fixed prompt.** If this component is a trained classifier, this stage retrains it against the pinned training data version, recording the library versions and seed used as artifact metadata. If this component is prompt-based instead — a fixed prompt sent to a pretrained model, with no weights changing on your side — this stage does nothing at all, and the pipeline moves straight to evaluation. This branch matters enough to call out explicitly: a huge share of real-world "ML" components in production today are prompt-based, not trained, and a pipeline that assumes every ML component needs a training stage wastes time and adds needless flakiness to changes that never touch a model weight.
3. **Evaluate against the golden set.** The candidate (freshly trained model, or the current prompt) runs against every example in the pinned golden dataset, and accuracy (or whatever metric fits the task) gets computed.
4. **Gate on the metric threshold.** The computed accuracy is checked against both conditions from Part 2 — the absolute floor and the regression-against-production-baseline check. If either fails, the pipeline stops here, the same way a failing unit test stops an ordinary build: no merge, no promotion, and a clear report of exactly which check failed and by how much.
5. **Only then, allow merge or promotion.** A candidate that clears both checks is allowed through — and its result (accuracy, data version, code commit, library versions, seed) becomes the new recorded baseline for the next run to be compared against.

Nothing in that pipeline is exotic. It's the same commit-build-test-gate shape Sessions 3.1 through 3.3 already built — with the "test" stage's assertion style replaced by a threshold check against a golden dataset, and two new pieces of provenance (data version, training environment metadata) recorded that an ordinary software build never had to track.

---

## Core path vs. Pro path

**Core path (developer):** understand why data versioning matters, be able to write and reason about a threshold-based validation gate (absolute floor + regression check), and know the honest limits of training reproducibility well enough not to promise more than a pinned run can deliver.

**Pro path (architect):** the harder question is how a gate's thresholds get chosen and governed at organizational scale — who owns the golden dataset's refresh cadence, what happens when a single hard threshold hides a slow multi-run decline that never quite regresses past the 2-point line on any single run, and how metric history gets stored and reviewed as a trend, not just a pass/fail per run. This session's exercise builds the Core-path gate; the project extends it into exactly that trend-tracking problem.

---

## Points to Remember

- **Data has to be versioned as rigorously as code** — a hash-based or tag-based data version tied to each training or evaluation run, not "whatever's in the shared drive," is the only way to answer "why did this model's behavior change" when the answer isn't in the code.
- **Model validation gates replace exact-match assertions with threshold checks** — an absolute floor (the model must clear a minimum bar in isolation) and a regression check against the current production baseline (the model must not be a meaningful step backward) are both necessary; either one alone misses real failures the other catches.
- **A validation gate is only meaningful if the golden dataset itself is pinned and versioned** — comparing today's run against yesterday's baseline is meaningless if the evaluation dataset silently changed in between.
- **Reproducible training runs pin code, data version, library versions, and random seed together** — and honestly, this buys "comparable results," not "bit-for-bit identical results": GPU floating-point non-determinism and certain parallel operations survive a fixed seed.
- **A CI pipeline for ML has the same shape as an ordinary pipeline** — data version check, train-or-skip, evaluate against golden set, gate on threshold, then merge/promote — with the "test" stage's assertion style changed and two new pieces of provenance recorded.

---

## Quick Check: Fill in the Blanks

1. A model's behavior is a function of its training __________ every bit as much as it's a function of its code.
2. A validation gate typically checks two conditions: an absolute floor, and a __________ check against the current production baseline.
3. A validation gate is only meaningful if the __________ dataset it evaluates against is itself pinned and versioned between runs.
4. Reproducible training runs pin code, data version, library versions, and a fixed random __________ where feasible.
5. GPU floating-point operations and certain __________ operations can produce small non-deterministic differences even with a fixed seed.
6. A CI pipeline stage should __________ training entirely when the ML component is a fixed prompt sent to a pretrained model rather than a trained classifier.

**Answers:** 1. data — 2. regression — 3. golden — 4. seed — 5. parallel — 6. skip

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-03/session-3.4-quiz.md`](../../assessments/quizzes/week-03/session-3.4-quiz.md) · Answer key: [`assessments/answer-keys/week-03/session-3.4-quiz-answers.md`](../../assessments/answer-keys/week-03/session-3.4-quiz-answers.md)

Interview-style questions for this topic:

1. *"Why does 'the data lives in a shared drive as of some date' fail to count as real data versioning, and what does the real version of it look like?"*
2. *"Design a model validation gate for a CI pipeline. What two conditions should it check, and why does checking only one of them miss real failures?"*
3. *"A teammate says pinning a random seed guarantees identical results on every re-run of a training job. What's wrong with that claim?"*
4. *"Walk through the stages of a CI pipeline for a small ML classifier, including what happens differently if the component is a fixed prompt instead of a trained model."*
5. *"Why does a validation gate's regression check become meaningless if the golden dataset itself isn't versioned?"*

---

## Core path — guided activity

**Model Validation Gate.** You'll write a small, offline Python script that evaluates a rule-based classifier against a golden labeled dataset, computes accuracy, and exits non-zero if that accuracy falls below a hard floor or has regressed against a stored baseline — a runnable, stdlib-only version of the gate described in Part 2. Full instructions: [`codebase/exercises/week-03/session-3.4/`](../../codebase/exercises/week-03/session-3.4/).

## Pro path — extended challenge

You'll extend the gate to track metric history across multiple simulated CI runs, stored alongside the hard threshold check, and add trend detection that flags a gradual downward drift across several runs even when no single run regresses past the hard threshold — the subtler, more realistic failure mode a single-run gate alone would miss entirely.

## What's next

Session 3.5 — **Pipeline-as-Code** — moves from what a pipeline should check to how that pipeline actually gets defined, versioned, and reused as code, in GitHub Actions and GitLab CI internals.
