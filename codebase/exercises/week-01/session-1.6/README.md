# Exercise: Stand Up a Trunk-Based Repo with Branch Protection + a Postmortem Template

**Session:** 1.6 — Week 1 Lab: Mini Build Day
**Format:** Live build (a real Git repo, on a real platform) — ~45–60 minutes
**Files provided here:** `.github/workflows/ci.yml`, `greet.py`, `tests/test_greet.py`, `conftest.py`, `POSTMORTEM_TEMPLATE.md`, `branching-strategy.md`

---

## Why this exercise, and why it isn't a script you run

Every other exercise so far has been "write code, run it, check the output." This one is different on purpose: the artifact you're building today is a *repository configuration*, not a program. There's no `python solution.py` that proves branch protection works — the only way to know it works is to actually try to break it and watch it hold. That's the whole lesson of this lab day: verification, not configuration, is the skill.

## What you're building

A real Git repository (create one on GitHub, GitLab, or whatever platform you use — these instructions use GitHub's terms; GitLab's equivalents are noted inline) with:

1. A `main` branch protected by a real policy: 1 required approving review, 1 required passing CI status check, no direct pushes or force-pushes allowed.
2. A working CI check — the trivial `greet.py` module and its tests, provided here, wired into `.github/workflows/ci.yml`.
3. A copy of `POSTMORTEM_TEMPLATE.md` living at `.github/POSTMORTEM_TEMPLATE.md` in your repo.
4. A `branching-strategy.md` (or `CONTRIBUTING.md`) documenting the convention for a new team member.
5. Proof — not just configuration — that the protection rule actually blocks a direct push.

## The tasks

### Task 1 — Create the repo and land the CI workflow first

Create a new repository with a `main` branch. Copy `greet.py`, `tests/test_greet.py`, `conftest.py`, and `.github/workflows/ci.yml` from this folder into it, preserving the folder structure. Push directly to `main` — this is the *one* time in this whole exercise you're allowed to push straight to `main`, because branch protection doesn't exist yet. Confirm the "Lint and test" job actually runs and goes green in your platform's Actions/CI tab. If it fails, read the log — a real, small CI job that never actually ran red-to-green once isn't proof of anything.

### Task 2 — Turn on branch protection, stated as one sentence

Configure branch protection on `main` so it matches exactly: *require 1 approving review, require the "Lint and test" check to pass, and disallow force-pushes and direct pushes, with no administrator exemption.* (GitHub: Settings → Branches → Add branch protection rule. GitLab: Settings → Repository → Protected branches, plus Settings → Merge requests for approval rules.) If your platform won't let you select "Lint and test" as a required check yet, that's the ordering lesson from Task 1 — go confirm the workflow has run at least once first.

### Task 3 — Add the postmortem template to the repo

Copy `POSTMORTEM_TEMPLATE.md` into `.github/POSTMORTEM_TEMPLATE.md` in your repo (do this on a branch, via a pull request — not a direct push, since protection is now on). Read through every section before moving on: notice that each one asks for something specific and checkable, not a vague "what went wrong" prompt.

### Task 4 — Write your own branching-strategy.md

Using the provided `branching-strategy.md` as a reference structure, write your own version describing *your* repo: your actual branch naming convention, the actual protection rules you configured in Task 2, and the actual day-to-day sequence a contributor follows. Open this as a pull request too. This is your first real test of the workflow you just built — watch the CI check run against your own PR.

### Task 5 — Prove the protection rule actually works

Clone your repo locally. On `main`, make a trivial one-line change (e.g., edit the README) and run:

```
git commit -am "test: attempt a direct push to main"
git push origin main
```

This should be **rejected**. Read the actual error message your platform gives you — save it (a screenshot or a pasted terminal log) as your evidence. Then make the same change on a feature branch, open a pull request, and confirm two things: the required CI check runs and reports status on the PR, and the merge button stays disabled until both the check and a review are satisfied.

### Task 6 — Debug the workflow

This CI workflow is meant to run on every push and every pull request targeting `main`, and to fail the build if the code doesn't lint cleanly — but as written, it silently never blocks anything. Find the bug.

```yaml
name: CI

on:
  push:
    branches: ["**"]
  pull_request:
    branches: [main]

jobs:
  build:
    name: Lint and test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - name: Install dependencies
        run: pip install pytest flake8
      - name: Lint
        run: flake8 --max-line-length=100 greet.py tests || true
      - name: Run tests
        run: pytest -q
```

*Hint:* look closely at the `Lint` step. `|| true` makes a shell command always report success, no matter what the command it follows actually returned — so even if `flake8` finds real lint errors, this step exits 0 and the job goes green regardless. The fix is simply to remove `|| true`, so a real lint failure actually fails the job (and therefore actually blocks the branch-protected merge, which is the entire point of wiring it in as a required check).

## What "done" looks like

- Your repo's Actions/CI tab shows at least one green run of "Lint and test" against `main`, from before protection was turned on.
- Your branch protection settings match the one-sentence policy in Task 2, exactly.
- `.github/POSTMORTEM_TEMPLATE.md` exists in your repo, added via a reviewed PR, not a direct push.
- Your own `branching-strategy.md` exists, describing your actual configured policy, not a generic restatement of "we use trunk-based development."
- You have an actual rejected-push error message as evidence for Task 5 — not just a claim that protection is "on."

## Checking your work

There's no automated grader for a repository-configuration exercise like this one. Once you've completed all six tasks, compare your `POSTMORTEM_TEMPLATE.md` usage and `branching-strategy.md` against the worked reference in [`codebase/solutions/week-01/session-1.6/`](../../../solutions/week-01/session-1.6/), which includes a sample incident filled into the template end to end. Your wording will (and should) differ — what matters is whether your template's sections are specific enough to resist a shallow answer, and whether your branching doc tells a genuinely new contributor everything they'd need without asking.

## Pro path

See this session's Pro path challenge in the chapter itself: split lint and test into two independently required status checks, then write a short paragraph arguing where the line is between "enough required checks to trust `main`" and "so many gates that people start looking for ways around review entirely."
