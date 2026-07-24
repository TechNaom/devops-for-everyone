# Session 1.6: Week 1 Lab — Mini Build Day

**Week:** 1 — Foundations & DevOps Culture
**Format:** Live build session + self-paced extension + quiz
**Reading time:** ~15 minutes (this session is mostly building, not reading)

---

## Why this chapter exists

Five sessions in, you've built a real mental model: what DevOps actually is versus the myths around it, the shape of the delivery lifecycle from commit to operate, why trunk-based development beats long-lived feature branches at scale, where the ML lifecycle quietly diverges from the software lifecycle, and how a blameless postmortem process changes what an organization actually does after something breaks. Today, none of that is new information. Today is about *proving to yourself* that it connects — by standing up one small, real Git repository, configured the way a working team would actually configure one.

That distinction — "configured the way a working team would actually configure one" — is the whole point of this lab. It would be easy to create a repo, write a paragraph about branch protection, and call it done. That's not what you're doing today. You're going to actually turn on protection rules, actually wire up a status check that has to pass, actually try to break your own rules with a direct push, and watch it get rejected. There's a real difference between "I understood branch protection when I read about it" and "I've watched GitHub refuse to let me push straight to main." Today is where you find out which one is true for you — and it's also the first artifact in what will become a portfolio: a real repository, configured correctly, that you can point to and say "I built this, and here's why every piece of it exists."

This also isn't a random assignment bolted onto the end of the week. It's the same repo you'll keep extending for the rest of the program — every future lab day adds to it, never replaces it. Session 3.6 adds a real CI pipeline on top of the trivial one you build today. Session 8.6 adds GitOps-managed delivery. The habits you set today — protection first, a real status check, documentation a new hire doesn't have to ask about — are the habits every later session assumes you already have.

---

## Part 1: System Design — What the Finished Build Actually Looks Like

Before touching a keyboard, look at what "done" is supposed to look like. A finished build for today has exactly four pieces, and each one exists because of a specific failure mode it prevents.

**1. A `main` (trunk) branch with real protection rules.** Not "a branch called main" — a branch where the platform itself enforces the team's stated policy: at least one approving review is required before a pull request can merge, a named CI status check must report success before merge is even offered as an option, and direct pushes to `main` are disallowed entirely, including from repo admins unless they deliberately override. This is what makes trunk-based development (Session 1.3) actually trunk-based in practice rather than in theory — the whole model depends on `main` always being releasable, and that guarantee is worthless if it's just a convention everyone's supposed to remember.

**2. A working, minimal CI check.** It doesn't need to be sophisticated. It needs to be *real* — an actual job that actually runs, actually can fail, and is actually wired into the branch protection rule as the required check. A repo with elaborate protection rules pointing at a CI job that doesn't exist, or that always trivially passes, has the shape of safety with none of the substance. Today's check is deliberately small: a lint pass and a couple of unit tests against a two-function toy module. The size of the check isn't the point — the point is that a status check, wired correctly, is a real gate a human can't route around by accident.

**3. A documented incident-review template, living in the repo.** Session 1.5 covered why blameless postmortems change behavior; today that idea becomes an artifact — a file at `.github/POSTMORTEM_TEMPLATE.md` a real team would actually open the next time something breaks. A template that exists only as a concept in someone's head gets skipped under pressure. A template that's one click away in the repo, with specific section prompts instead of vague headers, gets used.

**4. A short document explaining the convention.** A `docs/branching-strategy.md` (or a `CONTRIBUTING.md`) that tells a new team member, in plain language, how this team branches, what "trunk-based" means for their day-to-day workflow, and what the protection rules are and why. This is the piece people skip because it feels like homework rather than "real" engineering — and it's exactly the piece that determines whether a new hire's first week involves asking five people the same question or reading one file.

Notice the shape of this: none of these four pieces is individually hard. A protected branch is a settings toggle. A CI check is a dozen lines of YAML. A template is a markdown file with good headers. Documentation is a page of honest prose. The skill being tested today isn't difficulty — it's discipline: actually doing all four, and doing each one so it would survive contact with a real team, not just a screenshot.

---

## Part 2: The Build, Step by Step

**Step 1 — Create the repository.** Nothing exotic: a new Git repository, on GitHub, GitLab, or whatever platform your team uses (this chapter describes GitHub-style settings; GitLab's "merge request approvals" and "push rules" do the same job under different names). Initialize it with a `main` branch and a minimal README.

**Step 2 — Add the CI workflow before you protect anything.** This ordering matters and is a common mistake: if you turn on "require a status check" before that check has ever run once against your default branch, most platforms won't let you select it — the platform needs to have *seen* the check exist first. So: add `.github/workflows/ci.yml`, push it once to `main` directly (this is the one and only time you're allowed to push straight to `main` in this whole exercise — before protection exists), and confirm it runs and reports success.

The workflow itself should be genuinely small. This session's exercise scaffold ships exactly this: a two-function Python module, a couple of unit tests, and a lint pass, wired into a single job:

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
      - name: Check out repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Install dependencies
        run: pip install pytest flake8

      - name: Lint
        run: flake8 --max-line-length=100 greet.py tests

      - name: Run tests
        run: pytest -q
```

Nothing about this is impressive, and that's deliberate. What matters is that it is *real*: if someone breaks the lint rule or breaks the test, this job actually turns red, and a red job is what branch protection will actually key off of.

**Step 3 — Turn on branch protection, describing the policy concretely.** Whatever platform you're on, the policy you're configuring is the same, and it should be describable in one sentence: *require at least 1 approving review, require the "Lint and test" check to pass, and disallow force-pushes and direct pushes to `main`, with no exceptions for administrators.* Configure exactly that. Resist the temptation to also turn on five other settings you don't yet understand — a policy you can state in one sentence is one you can actually reason about and defend in an interview.

**Step 4 — Write the postmortem template.** Reuse the structural spine from Session 1.5 (trigger vs. systemic cause, a timeline, concrete follow-up items, a one-sentence leadership summary), but this time the deliverable is the *reusable template itself*, not a one-off filled-in worksheet — a file any team member can copy the next time something breaks, with prompts specific enough that filling it in produces something useful rather than a wall of vague prose.

**Step 5 — Write the branching-strategy doc.** State, plainly: this repo uses trunk-based development — short-lived branches off `main`, merged via reviewed pull requests, no long-lived `develop` or `release` branches. State the protection rules exactly as configured in Step 3. State what a contributor should actually do: branch, commit, open a PR early, wait for the check and a review, merge, delete the branch.

**Step 6 — Prove it, don't just configure it.** Open a terminal, clone the repo, make a trivial change on `main` locally, and attempt `git push origin main` directly. Watch it get rejected. Then make the same change on a feature branch, open a pull request, watch the CI check run, and watch GitHub refuse to offer a merge button until both the check and the review are satisfied. This step is the one people skip, and it's the one that actually matters — see Part 3.

---

## Part 3: "Done Well" vs. "Done Technically"

It's entirely possible to produce a repo with all four pieces present and still have missed the point.

**Done technically (passes, but misses the point):** Branch protection is switched on in the settings UI, but nobody ever opens a pull request to confirm it actually blocks anything — so a typo in the configuration (the required check's name doesn't quite match the actual job name, for instance) goes unnoticed, and the rule silently does nothing. The postmortem template exists as a file, but its sections are just "What happened?" and "What will we do?" — vague enough that filling it in produces the same generic paragraph every time, teaching nothing about *why* the incident happened systemically. The branching-strategy doc is three sentences that restate "we use trunk-based development" without saying what that means for someone opening their first PR tomorrow morning.

**Done well (the actual goal):** The learner actually attempted a direct push to `main` and watched it get rejected with GitHub's real error message — not assumed the rule works because the checkbox is ticked. The postmortem template has specific, pointed section prompts (a timeline table, an explicit "Flow / Feedback / Continual Learning" breakdown, a rule that follow-up items must be checkable, not aspirational) that would make it genuinely hard to fill in shallowly even under time pressure. The branching-strategy doc reads like something written for a specific new hire, not a general essay — it says what branch name convention to use, what "short-lived" means in days, and what happens if CI fails on your PR.

The gap between these two versions isn't more files or more YAML — it's whether each artifact was actually exercised against reality once. A protection rule nobody has tried to break is a rule you're *hoping* works. A template nobody has tried to fill in under a realistic scenario is a template you're *hoping* is specific enough. Verification, not configuration, is the actual skill this lab is testing — and it is exactly the instinct DevOps culture is trying to build in you: don't trust that a safeguard works, prove it.

---

## Part 4: Reflection — What Clicked, What's Still Fuzzy

Before moving into Week 2, take five honest minutes (genuinely worth doing, not a suggested platitude) to answer these for yourself:

- Could you explain, without looking back at any chapter, *why* trunk-based development needs branch protection to actually mean anything — what specifically goes wrong without it? If this feels shaky, Session 1.3 is worth a second pass.
- When you attempted the direct push to `main` in Step 6, did it get rejected the way you expected? If it didn't — if the push went through — that's not a minor bug to shrug off; it means one of your protection settings doesn't say what you think it says, and it's worth tracing exactly which one before moving on.
- Did writing the postmortem template surprise you anywhere — a section that felt easy to write in the abstract but hard to imagine someone actually filling in honestly during a real incident? That surprise is useful information about the gap between knowing the Three Ways (Session 1.1) and being able to operationalize them.

This isn't busywork. The single best predictor of struggling with CI (Week 3) and GitOps-managed delivery (Week 8) is carrying forward an unexamined gap in how branch protection and status checks actually interact — because every later lab day builds directly on top of the repo you're standing up today.

---

## Points to Remember

- **A repo isn't "trunk-based" just because everyone agrees to branch off `main`.** Trunk-based development is only real once branch protection actually enforces that `main` stays releasable — reviewed PRs, a required passing check, no direct pushes.
- **A branch protection rule you haven't tested is a rule you're hoping works.** The only way to know a direct push is actually rejected is to attempt one and watch it fail.
- **A postmortem template's value lives in its section prompts' specificity**, not its existence. Vague headers produce vague write-ups; concrete prompts (a timeline, a per-Way breakdown, a checkable-follow-up rule) produce write-ups a team can actually learn from.
- **Documentation that a new hire would actually read beats documentation that merely exists.** A `branching-strategy.md` that states the exact policy and the exact day-to-day workflow prevents five people from being asked the same question in week one.
- **This repo doesn't end today.** Every remaining lab day in this program extends it — Week 3 adds real CI depth, Week 8 adds GitOps delivery. What you configure today is the foundation every later Mini Build Day assumes is already solid.

---

## Quick Check: Fill in the Blanks

1. Trunk-based development only becomes real in practice once branch __________ actually enforces that `main` stays releasable.
2. A branch protection rule you haven't __________ is a rule you're only hoping works.
3. The honest way to confirm a direct push to `main` is rejected is to actually __________ one and watch it fail.
4. A postmortem template's usefulness comes from the __________ of its section prompts, not merely from the file existing.
5. The document that tells a new team member how branching works day to day, without them having to ask, is typically named __________ or `docs/branching-strategy.md`.

**Answers:** 1. protection — 2. tested (or attempted/verified) — 3. attempt (or push) — 4. specificity — 5. CONTRIBUTING.md

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-01/session-1.6-quiz.md`](../../assessments/quizzes/week-01/session-1.6-quiz.md) · Answer key: [`assessments/answer-keys/week-01/session-1.6-quiz-answers.md`](../../assessments/answer-keys/week-01/session-1.6-quiz-answers.md)

Interview-style questions for this topic:

1. *"You inherit a repo where `main` is described as 'protected,' but a teammate just pushed a hotfix straight to it. Walk me through how you'd figure out why the protection rule didn't do its job."*
2. *"What's the actual difference between a postmortem template and a good postmortem template? Give a concrete example of a section prompt that fails and one that works."*
3. *"Why does branch protection need a real CI status check, not just a review requirement, to make trunk-based development safe?"*
4. *"A new engineer asks why your team doesn't use long-lived feature branches. What's your answer, and what would change your mind?"*
5. *"What's the first thing you'd verify, personally, after configuring branch protection on a new repository — and why that, specifically?"*

The full Week 1 written exam, covering all six sessions, is in [`assessments/written-exams/week-01-exam.md`](../../assessments/written-exams/week-01-exam.md).

---

## Core path — guided activity

Stand up the full repo described in Part 1: protected `main`, the working CI check, the postmortem template, and the branching-strategy doc — then complete Step 6 and confirm a direct push actually gets rejected. Full starter structure: [`codebase/exercises/week-01/session-1.6/`](../../codebase/exercises/week-01/session-1.6/).

## Pro path — extended challenge

Extend the build with a second required status check (for instance, split lint and test into two separate jobs so both must independently pass), and write a short paragraph arguing, from an architect's seat, when a *second* required check starts producing more friction than safety for a small team — where's the line between "enough gates to trust `main`" and "so many gates that people start looking for ways around review entirely"? This tension — safety vs. flow — is the same First Way trade-off Session 1.1 introduced, now applied to a concrete policy decision.

## What's next

**Week 2: Linux, Networking & Scripting for DevOps** begins next. The repo you configured today keeps being the place you practice in — Week 2's shell scripts and Python tooling will start living inside it, protected by the same rules you just proved actually work.
