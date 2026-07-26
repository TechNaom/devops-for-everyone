# Session 3.6: Week 3 Lab — Mini Build Day

**Week:** 3 — Continuous Integration
**Format:** Live build session + self-paced extension + quiz
**Reading time:** ~15 minutes (this session is mostly building, not reading)

---

## Why this chapter exists

Five sessions in, you've built a real mental model of continuous integration: what CI actually buys a team (fast feedback, not just automation for its own sake), how to design a build pipeline with real stages and caching, how to make automated testing trustworthy instead of a wall of flaky noise, what changes once a *model* — not just code — is the thing being shipped, and how to turn all of that into reusable, version-controlled pipeline definitions instead of five slightly different YAML files copy-pasted across repos. Today, none of that is new information. Today is about proving to yourself that it connects, by building one small, real pipeline that does two genuinely different jobs at once: it tests application code the way any software team would, and it validates a model artifact the way an AI-platform team has to — and it refuses to let a pull request merge unless *both* checks pass.

This is the first artifact in this program that looks like what an actual AI-platform engineer builds day to day. Most tutorials teach "CI for code" and "CI for ML" as if they're two separate disciplines living in two separate repos, maintained by two separate teams who occasionally argue about whose pipeline is slower. In practice, on any team that ships a product with a model embedded in it, they're one pipeline; a pull request that changes the pricing logic and a pull request that swaps in a retrained classifier both have to pass through the same gate before `main` accepts them, and the fastest, cheapest checks have to run first so nobody waits ten minutes for a model-validation job just to find out they had a typo. That ordering discipline — fail-fast, cheap checks first, expensive checks second, nothing merges unless the whole chain is green — is the actual skill this lab tests, and it's exactly the muscle you'll keep using every time containers, Kubernetes, and delivery pipelines add more stages to this same instinct in later weeks.

This is also the same repo-building instinct from Session 1.6, aimed at a sharper target. Session 1.6 proved that a protected branch and a required check are real, enforced things, not conventions. Today's build reuses that exact foundation — the repo you're working in still needs a protected `main` with a required status check — but now there are *two* required things gating that merge button instead of one, and the ordering between them is a deliberate design decision, not an accident of which job you wrote first.

---

## Part 1: System Design — What the Finished Build Actually Looks Like

Before touching a keyboard, look at what "done" is supposed to look like. Today's build has exactly three pieces, and each one exists because of a specific failure mode it prevents.

**1. A small Python service with real unit tests.** Not a toy that always passes — a service with actual branching logic (a discount rate lookup, a free-shipping threshold, input validation that raises on bad data) and a test suite that exercises the interesting edges, not just the happy path. This is the "traditional CI" half of the build: the same testing-pyramid thinking from Session 3.1, applied to something concrete enough to actually break.

**2. A model-validation gate: a golden-dataset accuracy check with a threshold.** This reuses the pattern introduced in Session 3.4 — a small model artifact (here, a lightweight keyword-weighted classifier, stored as a versioned `model.json` file, standing in for a real trained model) is scored against a fixed, held-out "golden" dataset of known-correct examples, and the pipeline fails outright if accuracy drops below a stated threshold. The model itself doesn't need to be sophisticated for the lesson to land: what matters is that a *number* — not a vibe, not "it looked fine when I tried it" — decides whether the model is allowed to ship.

**3. One GitHub Actions workflow wiring both into a single gate, with the ordering that matters.** This is the actual deliverable. Both checks live in one `ci.yml`, as two jobs: `unit-tests` runs first because it's fast (seconds, not minutes) and catches the cheapest class of mistake, and `model-gate` runs second, explicitly declared to depend on `unit-tests` passing via a `needs:` relationship. This is Session 3.1's fail-fast principle made concrete: there is no reason to spend compute validating a model against a golden dataset if the application code underneath it doesn't even pass its own unit tests. Both jobs are wired as required status checks on the protected `main` branch from Session 1.6 — a pull request cannot merge unless both are green.

<div class="diagram">
Pipeline shape (fast check first, model gate second, gated on both)

PR opened
   │
   ▼
┌─────────────────────────┐
│  unit-tests              │   fast: lint + pytest against the
│  (Lint + pytest, ~sec)   │   pricing service. Fails first, fails
└──────────┬───────────────┘   cheap, fails fast.
           │  needs: unit-tests
           ▼
┌─────────────────────────┐
│  model-gate               │   slower: classifier unit tests, then
│  (accuracy vs. threshold) │   score model.json against the golden
└──────────┬───────────────┘   dataset. Only runs if unit-tests passed.
           │
           ▼
   Both required on `main` → merge button unlocks only if BOTH are green
</div>

Notice what this system design deliberately does *not* do: it doesn't run both jobs in parallel "to save time." Running them in parallel would mean a broken model-validation job burns real compute checking a model against a golden dataset even when the underlying service code is already known to be broken — the exact waste fail-fast ordering exists to prevent. Speed here isn't "run everything at once"; it's "fail on the cheapest possible signal first."

---

## Part 2: The Build, Step by Step

**Step 1 — Build the pricing service.** This session's scaffold ships a small `pricing.py`: a loyalty-tier discount calculator with a free-shipping threshold. It has real logic worth testing — four discount tiers, a threshold where shipping becomes free, and input validation that raises `ValueError` on a negative subtotal or an unknown tier, instead of silently returning nonsense.

```python
def apply_discount(subtotal, tier):
    if subtotal < 0:
        raise ValueError("subtotal cannot be negative")
    rate = discount_rate(tier)
    return round(subtotal * (1 - rate), 2)


def total_price(subtotal, tier):
    discounted = apply_discount(subtotal, tier)
    return round(discounted + shipping_fee(discounted), 2)
```

**Step 2 — Write unit tests that actually exercise the edges.** The scaffold's `tests/test_pricing.py` doesn't just check that `total_price(100, "gold")` returns a plausible number — it checks the boundary at the free-shipping threshold, checks that an unknown tier raises instead of defaulting silently, and checks a case where the discount itself pushes a subtotal from "would have paid shipping" to "now qualifies for free shipping" — the kind of interaction bug that only shows up when you test the composition of two functions together, not each one in isolation.

**Step 3 — Build the model-validation gate.** This reuses Session 3.4's golden-dataset pattern directly. `model.json` holds a small set of keyword weights and a decision threshold — standing in for a trained model artifact. `golden_dataset.csv` holds ten hand-labeled examples (support-ticket text and an "urgent" / "not_urgent" label) that represent ground truth. `model_gate.py` scores the model against every row, computes accuracy, and exits non-zero if that accuracy falls under a required threshold:

```python
def evaluate(rows, model):
    correct = 0
    results = []
    for row in rows:
        predicted = classify(row["text"], model)
        is_correct = predicted == row["label"]
        correct += int(is_correct)
        results.append((row["text"], row["label"], predicted, is_correct))
    accuracy = correct / len(rows) if rows else 0.0
    return accuracy, results


ACCURACY_THRESHOLD = 0.85
if accuracy < ACCURACY_THRESHOLD:
    sys.exit(1)   # the gate — a PR cannot merge past a failing exit code
```

This is deliberately not a "real" trained model with a training loop — the lesson here is about the *gate* around a model artifact, not about model training. Swap `model.json` for a serialized scikit-learn or PyTorch model and a real evaluation harness, and the shape of this gate — score against a fixed golden set, compare to a threshold, fail the build if it regresses — is identical to what a production AI-platform team runs.

**Step 4 — Wire both into one GitHub Actions workflow, in the right order.** This is where the two previous steps actually become "one build" instead of two unrelated scripts:

```yaml
name: CI

on:
  push:
    branches: ["**"]
  pull_request:
    branches: [main]

jobs:
  unit-tests:
    name: Unit tests (pricing service)
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install -r requirements.txt
      - name: Lint pricing service
        run: flake8 --max-line-length=100 service
      - name: Run pricing service unit tests
        run: pytest service/tests -q

  model-gate:
    name: Model validation gate (golden dataset)
    needs: unit-tests
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install -r requirements.txt
      - name: Run classifier unit tests
        run: pytest model_gate/tests -q
      - name: Run model validation gate against the golden dataset
        run: python model_gate/model_gate.py
```

The single line doing the most work in this whole file is `needs: unit-tests` on the `model-gate` job. Delete it, and both jobs still run and both still have to pass to merge — but they'd run *concurrently*, silently abandoning the fail-fast ordering that's the entire point of today's system design. This is Session 3.5's "pipeline as code" idea in its smallest possible form: the dependency between two checks is a fact about the pipeline, and it belongs in the YAML, not in a person's memory of "oh yeah, we usually run tests before the model check."

**Step 5 — Wire both jobs as required status checks on `main`.** Exactly as in Session 1.6: push this workflow once, unprotected, confirm both jobs actually run and report status, then turn on branch protection requiring *both* `Unit tests (pricing service)` and `Model validation gate (golden dataset)` by their exact names. A pull request that only breaks the model gate, or only breaks the unit tests, should be blocked either way.

**Step 6 — Prove it, both directions.** Break a unit test on purpose and open a PR — watch `unit-tests` fail red, and watch `model-gate` never even start, because its dependency didn't pass. Then fix that, but swap in a deliberately worse `model.json` (this session's scaffold includes one) and open a second PR — watch `unit-tests` pass, `model-gate` start, and then fail on the accuracy check specifically, with the exact accuracy number and which golden-dataset rows it missed printed in the log.

---

## Part 3: "Done Well" vs. "Done Technically"

It's entirely possible to wire both checks into one workflow and still have built something that technically works but practically fails an engineer at 2am.

**Done technically (passes, but misses the point):** Both jobs exist and both are required, but they're named `tests` and `model check` — generic enough that a failure notification tells you nothing beyond "something in CI is red." The two jobs run in parallel because nobody added `needs:`, so a broken unit test and an expensive model-validation run both burn compute and both report failure at roughly the same time, and now whoever's looking at the PR has to open both logs to figure out which failure is the *real* one versus a downstream symptom. The model gate's failure output is a bare `AssertionError` with no accuracy number and no indication of which golden-dataset examples it got wrong — so fixing it means re-running it locally with print statements added, rather than reading the CI log and immediately knowing what broke.

**Done well (the actual goal):** The jobs are named for what they check — `Unit tests (pricing service)` and `Model validation gate (golden dataset)` — so a failure notification alone tells a teammate which system is broken before they even open the log. `needs: unit-tests` on the model-gate job means a broken unit test fails fast, in seconds, and the model-validation job never even starts, so nobody's waiting on an expensive check that was always going to be moot. The model gate's own output prints the golden dataset size, the computed accuracy, the required threshold, and a per-row `[OK]`/`[MISS]` breakdown — so an engineer reading the failed CI log knows, without running anything locally, exactly how far off the model was and on which examples specifically.

The gap between these two versions isn't more YAML or a fancier model — it's whether the pipeline was built to be *read* under pressure, by someone who didn't write it, at the exact moment something's broken and merge is blocked. A pipeline that technically enforces both gates but tells you nothing about *why* it failed just moves the debugging cost from "before merge" to "during the incident of figuring out why CI is red," which is a worse time to pay it.

---

## Part 4: Reflection — What Clicked, What's Still Fuzzy

Before moving into Week 4, take five honest minutes to answer these for yourself:

- Could you explain, without looking back at any chapter, *why* the model-validation job should depend on the unit-test job passing first, rather than the other way around, or running both at once? If the reasoning feels shaky, Session 3.1's fail-fast framing is worth a second pass.
- When you swapped in the deliberately worse `model.json` in Step 6, did the failure output actually tell you what was wrong without you needing to add debugging code? If it didn't, that's a real signal about the gap between "the gate technically works" and "the gate is actually useful to a teammate under pressure" — the exact distinction Part 3 covers.
- Session 3.4 introduced golden-dataset validation as a concept; today you built one from scratch. Was there a moment building `model_gate.py` where the idea felt more concrete than it did reading about it — or a moment where it still felt abstract? That gap is useful information about which parts of "CI for ML" you've actually internalized versus which parts you can currently only describe.

This isn't busywork. The single best predictor of struggling with containerized model packaging (Week 4) and progressive delivery for models (Week 8) is carrying forward a shaky mental model of *why* a model-validation gate needs to be a real, numeric, threshold-based check wired into the same merge-blocking mechanism as ordinary code review — because every later session that touches "shipping a model" assumes you already believe that, not just know it as a fact.

---

## Points to Remember

- **A hybrid pipeline is not two pipelines that happen to live in the same file.** Wiring application-code testing and model validation into one workflow, with an explicit dependency between them, is what makes "a PR can't merge unless both pass" actually true rather than aspirational.
- **Fail-fast ordering is a deliberate design decision, encoded as `needs:`, not a default.** Without it, an expensive model-validation job can run and burn compute even when the underlying code is already known to be broken.
- **A model-validation gate is a number compared to a threshold, not a vibe.** "It looked fine when I checked it" is not a gate; `if accuracy < ACCURACY_THRESHOLD: sys.exit(1)` is.
- **Job names and failure output are part of the design, not an afterthought.** A pipeline that's technically correct but tells a teammate nothing about *why* it failed just delays the real debugging cost to the worst possible moment.
- **This build extends the repo from Session 1.6, not replaces it.** The same protected `main` and the same "verify, don't just configure" discipline apply — there are just two required checks gating it now instead of one.

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-03/session-3.6-quiz.md`](../../assessments/quizzes/week-03/session-3.6-quiz.md) · Answer key: [`assessments/answer-keys/week-03/session-3.6-quiz-answers.md`](../../assessments/answer-keys/week-03/session-3.6-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk me through why a model-validation job should depend on a unit-test job passing first, rather than running the two in parallel to save time."*
2. *"A teammate says their CI is 'basically done' because both a code-test job and a model-check job are green on every PR. What would you want to verify before agreeing?"*
3. *"Design, at a high level, a required-checks policy for a repo that ships both application code and a model artifact. What's required, what's optional, and why?"*
4. *"A model-validation gate starts failing on every PR, even ones that don't touch the model. How do you start investigating?"*
5. *"How would you explain the difference between 'CI for code' and 'CI for ML' to someone who's only ever worked on the code side — and where do the two actually converge?"*

The full Week 3 written exam, covering all six sessions, is in [`assessments/written-exams/week-03-exam.md`](../../assessments/written-exams/week-03-exam.md).

---

## Core path — guided activity

Build the full pipeline described in Part 1: the pricing service and its tests, the model-validation gate and the golden dataset, and one `ci.yml` wiring both jobs together with correct `needs:` ordering — then complete Step 6 and confirm both failure modes (a broken unit test, and a regressed model) actually block the pipeline the way you'd expect. Full starter structure: [`codebase/exercises/week-03/session-3.6/`](../../codebase/exercises/week-03/session-3.6/).

## Pro path — extended challenge

Add a third, genuinely optional job — for instance, a code-coverage report or a dependency-vulnerability scan — that runs in parallel with `model-gate` (not blocking it, and not blocked by it) and is visible on the PR but *not* set as a required status check. Then write a short paragraph arguing, from an architect's seat, how you'd decide which checks in a real pipeline earn "required" status and which stay informational-only — where's the line between "this gate protects `main`" and "this is useful information that shouldn't be allowed to block a release by itself"?

## What's next

**Week 4: Containers Deep Dive** begins next. The same instinct you practiced today — small, real, fast checks gating a merge, ordered so the cheapest signal fails first — comes back immediately in Week 4's lab, where a multi-stage Docker build, a security scan, and a registry push all have to be wired into one pipeline with the same discipline.
