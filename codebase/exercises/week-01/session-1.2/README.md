# Exercise: Trace a Change and Compute the Metrics

**Session 1.2 — The Software Delivery Lifecycle, End to End**
**Path:** Core

## What you're building

Two small, connected deliverables:

1. A filled-in **worksheet** that maps one real (or realistic) code change
   through all seven lifecycle stages from the lesson, and identifies which
   DORA metrics apply to it.
2. A working **Python script** (`dora_metrics.py`) that computes deployment
   frequency and lead time for changes from a sample list of deployment
   timestamps — turning "how fast can we safely ship a one-line change"
   from a phrase into a number.

No API keys, no installation beyond Python 3 (the standard library is all
you need — check with `python --version`).

## Part 1: The worksheet

Open `worksheet_template.md`. Pick a change — a real one from your own work
if you have one handy, or a realistic one you invent (a bug fix, a small
feature, a config change). Fill in every stage:

- What specifically happens at Commit, Build, Test, Package, Deploy,
  Operate, and Feedback for *this* change.
- Who or what is responsible at each stage (a person, a team, an automated
  system, or some mix).
- Which of the four DORA metrics this change's journey would feed into,
  and why.

There's a fully worked example in
[`codebase/solutions/week-01/session-1.2/worksheet_example.md`](../../../solutions/week-01/session-1.2/worksheet_example.md)
once you've made a genuine attempt of your own — don't peek first, the
value here is in doing the mapping yourself.

## Part 2: The metrics script

Open `dora_metrics.py`. It contains a sample list of deployment records
(`SAMPLE_DEPLOYMENTS`), each with a commit timestamp and a deploy timestamp,
and two functions with `# TODO` markers for you to complete:

- **`compute_lead_time_hours(commit_time, deploy_time)`** — return the
  number of hours between a commit landing and that change reaching
  production.
- **`compute_deployment_frequency(deploy_timestamps)`** — given a list of
  deployment timestamps, return the average number of deployments per day
  across the span they cover.

Run it with:

```bash
python dora_metrics.py
```

Once both functions are complete, it prints:

- the lead time for each individual change, plus the average
- the overall deployment frequency (deployments/day) for the sample period

## Checking your work

Compare your output against
[`codebase/solutions/week-01/session-1.2/dora_metrics.py`](../../../solutions/week-01/session-1.2/dora_metrics.py)
— run the solution script and confirm your numbers match. If they don't,
check first whether you're computing a time *difference* correctly (watch
for timestamps that cross midnight or span multiple days, like the review-
queue example from the lesson).

## Why this matters

This is the same exercise a real team runs the first time it wants to know
"are we actually shipping quickly and safely, or does it just feel that
way?" — a shared log of commit/deploy timestamps and a few lines of code is
enough to move that conversation from opinion to number.
