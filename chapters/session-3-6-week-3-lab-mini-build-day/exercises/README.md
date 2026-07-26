# Exercise: A CI Pipeline That Gates on Code Tests AND a Model Validation Check

**Session:** 3.6 — Week 3 Lab: Mini Build Day
**Format:** Live build (a real Git repo, on a real platform) — ~45–60 minutes
**Files provided here:** `service/pricing.py` + `service/tests/test_pricing.py`, `model_gate/classifier.py` + `model_gate/model.json` + `model_gate/model_regressed.json` + `model_gate/golden_dataset.csv` + `model_gate/model_gate.py` + `model_gate/tests/test_classifier.py`, `.github/workflows/ci.yml`, `buggy-ci.yml`, `requirements.txt`

---

## Why this exercise

Every prior exercise this week tested one idea in isolation: caching, flaky-test handling, a model-validation gate on its own, a reusable workflow. Today's build is the synthesis — one real GitHub Actions pipeline that tests a small Python service the traditional way *and* validates a model artifact against a golden dataset, wired together so a pull request cannot merge unless both pass, in the right order.

There's no `project/` folder for this session — this build *is* the week's capstone, in the same spirit as Session 1.6's repo-configuration lab.

## What you're building

A real Git repository (create one on GitHub, GitLab, or whatever platform you use — these instructions use GitHub's terms) containing:

1. `service/pricing.py` — a small loyalty-tier pricing calculator with real branching logic — and `service/tests/test_pricing.py`, a unit test suite that exercises its edges, not just the happy path.
2. `model_gate/` — a lightweight, dependency-free "model" (`classifier.py` + `model.json`), a golden dataset of ten labeled examples (`golden_dataset.csv`), and a gate script (`model_gate.py`) that scores the model against the dataset and fails if accuracy drops below 85%.
3. `.github/workflows/ci.yml` — one workflow, two jobs (`unit-tests` and `model-gate`), with `model-gate` declaring `needs: unit-tests` so the fast check gates the slower one.
4. Proof — not just YAML — that both checks actually block a merge, in the right order, for the right reasons.

## The tasks

### Task 1 — Run everything locally first

Before touching GitHub Actions, run the pieces locally and confirm you understand what each one does:

```
pip install -r requirements.txt
flake8 --max-line-length=100 service
pytest service/tests -q
pytest model_gate/tests -q
python model_gate/model_gate.py
```

The last command should print a per-row `[OK]` breakdown and end with `PASS: accuracy 100.0% meets the required 85.0% threshold.` and exit code 0. If any of this doesn't pass locally, don't move on to Task 2 — a check that doesn't work locally won't magically start working in CI.

### Task 2 — Watch the gate actually fail

Run the model gate a second time, but point it at the deliberately worse model artifact this exercise ships:

```
python model_gate/model_gate.py model_gate/model_regressed.json
```

This should print `80.0%` accuracy, a per-row breakdown showing exactly which two examples it missed, and exit with a non-zero code. Read the output closely — this is the same output a required CI check would show a teammate on a real pull request. Notice how much you can tell about *why* it failed without running anything else.

### Task 3 — Land the workflow, then turn on branch protection

Create a new repo with a `main` branch. Copy this folder's structure into it exactly — `service/`, `model_gate/`, `requirements.txt`, and `.github/workflows/ci.yml` — and push directly to `main` (the one and only time you're allowed to, since protection doesn't exist yet). Confirm both `Unit tests (pricing service)` and `Model validation gate (golden dataset)` actually run and go green. Then turn on branch protection requiring **both** checks by their exact names, plus 1 approving review, with no direct pushes and no admin exemption — the same policy shape from Session 1.6, just with two required checks instead of one.

### Task 4 — Prove the fail-fast ordering, both directions

Open a pull request that breaks a unit test on purpose (for example, change `FLAT_SHIPPING_FEE` in `pricing.py` without updating the tests). Watch `unit-tests` fail, and watch `model-gate` never start at all, because its `needs: unit-tests` dependency didn't succeed. Then fix that test, but swap in `model_gate/model_regressed.json` as `model_gate/model.json` in a second PR. Watch `unit-tests` pass, `model-gate` start, and then fail specifically on the accuracy check — with the same clear output you saw locally in Task 2, this time inside the CI log on a real PR.

### Task 5 — Debug the workflow

`buggy-ci.yml` (in the root of this folder, not wired into `.github/`) is meant to run the same two checks — but as written, it silently loses the ordering guarantee this whole lab is built around. Find the bug.

```yaml
jobs:
  unit-tests:
    name: tests
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install -r requirements.txt
      - run: flake8 --max-line-length=100 service
      - run: pytest service/tests -q

  model-gate:
    name: model check
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install -r requirements.txt
      - run: pytest model_gate/tests -q
      - run: python model_gate/model_gate.py
```

*Hint:* compare this to `.github/workflows/ci.yml`. Two things are missing, and they compound each other: the `model-gate` job has no `needs: unit-tests`, so both jobs start at the same time instead of the model gate waiting on the cheaper check — meaning a broken unit test and a broken model gate can both burn CI minutes and fail "simultaneously," with no clear signal about which one is the real, causally-first problem. And both jobs are named generically (`tests`, `model check`) instead of naming what they actually check — so a failure notification alone tells a teammate nothing. Fixing both is Part 3's "done well vs. done technically" contrast, made literal.

## What "done" looks like

- Both `flake8` and `pytest service/tests` pass locally, and `python model_gate/model_gate.py` prints a 100% accuracy pass.
- `python model_gate/model_gate.py model_gate/model_regressed.json` prints a clear failure with a specific accuracy number and specific missed rows.
- Your repo's Actions tab shows both `Unit tests (pricing service)` and `Model validation gate (golden dataset)` as separate, named, green jobs — with `model-gate` visibly starting *after* `unit-tests` completes.
- Your branch protection settings require both checks by name, plus 1 review, with no direct pushes.
- You've watched both failure modes from Task 4 actually happen on a real PR, not just read about them here.

## Checking your work

There's no automated grader for the branch-protection half of this exercise (see Session 1.6 for why). For the parts that *are* code, compare your fixed version of `buggy-ci.yml` against the worked reference in [`codebase/solutions/week-03/session-3.6/`](../../../solutions/week-03/session-3.6/), which includes the corrected workflow and a sample run log showing exactly what both the pass and fail cases look like in a real CI run.

## Pro path

See this session's Pro path challenge in the chapter itself: add a third, genuinely optional job that runs in parallel with `model-gate` (not blocking it, not blocked by it) and is visible on the PR but *not* a required status check — then argue where the line is between "this gate protects `main`" and "this is useful information that shouldn't block a release by itself."
