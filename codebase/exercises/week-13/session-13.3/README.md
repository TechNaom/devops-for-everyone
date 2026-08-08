# Exercise: Deployment Drift Detector

**Session:** 13.3 — Capstone Build Day I
**Format:** Self-paced, stdlib-only Python — no real cluster or GitOps controller needed.

## The idea

This chapter's whole point is that "reproducible from a clean state"
only means something if there's a way to actually check live cluster
state against the GitOps source of truth. This exercise builds that
check: given `declared_manifests.json` — corvus-desk's GitOps source of
truth — and `live_pods.json` — five pods currently running — flag every
drifted pod, every orphaned live pod, and every undeployed declaration.

## Files

- `declared_manifests.json` — 3 declared deployments, each with an
  image and an env dict.
- `live_pods.json` — 5 live pods, each with a deployment_name, image,
  and env dict.
- `drift_detector.py` — the script you'll complete. It loads both JSON
  files, runs three independent checks, and prints a full report. Four
  `TODO` functions are left for you; reporting and the CLI entry point
  are done for you.

## Your task

Open `drift_detector.py` and complete the four `TODO` functions:

1. `find_drifted_pods(live_pods, declared)` — flag a live pod whose
   deployment matches a declared entry but whose image or env differs.
2. `find_orphaned_live_pods(live_pods, declared)` — flag a live pod with
   no matching declared entry at all.
3. `find_undeployed_declarations(live_pods, declared)` — flag a declared
   entry with no matching live pod.
4. `audit_drift(...)` — a thin combinator assembling all three checks
   into one report.

Once all four are implemented, running:

```
python drift_detector.py declared_manifests.json live_pods.json
```

should print drifted pods, orphaned live pods, and undeployed
declarations as three separate sections, followed by a total flagged
count.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-13/session-13.3/`](../../solutions/week-13/session-13.3/)
— run the reference script against the same two JSON files and confirm
your output matches exactly. Full reasoning for every flagged case is in
[`chapters/session-13-3-capstone-build-day-i/exercises/solution/README.md`](../../../chapters/session-13-3-capstone-build-day-i/exercises/solution/README.md).

## Verifying it actually runs

```
python -m py_compile drift_detector.py
python drift_detector.py declared_manifests.json live_pods.json
```

The first command should produce no output (syntactically valid). The
second should print the full three-section report and a total flagged
count, once your four `TODO`s are implemented — no stack traces.
