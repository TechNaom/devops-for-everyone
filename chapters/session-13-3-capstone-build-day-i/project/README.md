# Project README: M1/M2 Build

## Files

- `scenario.md` — the setup: build your own M1 and M2, using this
  chapter's reference build as the standard. Read this first.
- `m1-m2-build-worksheet.md` — the file you complete: the four M1
  artifacts (Part 1), M1's acceptance bar actually run (Part 2), M2's
  tool-use enforcement (Part 3), and where your build differs from the
  reference build and why (Part 4).
- `m1-m2-build-solution.md` — corvus-desk's own M1/M2 build, described
  completely, as a model for the shape of a finished answer.

## The core tension this project is built around

The Core exercise's `drift_detector.py` checks whether a live cluster
matches a GitOps source of truth that already exists. This project asks
you to build that source of truth — and the service, IaC, and tool-use
layer it declares — in the first place. There's no script for that; it's
the actual build.

## How to work through it

1. Read `scenario.md` in full.
2. Build M1 and M2 for your own capstone (or corvus-desk, following the
   reference build).
3. Fill in every `___FILL_ME___` in `m1-m2-build-worksheet.md` with what
   you actually built and actually tested — not a hypothetical.
4. Compare against `m1-m2-build-solution.md`.

## Verifying the build is actually reproducible

Before considering M1 done, run the real test: tear down your
environment (or stand up a fresh one) and rebuild it from your IaC and
GitOps configuration alone, with zero manual steps. If that test requires
you to remember something you did by hand, M1 isn't done yet — go back
to Sub-topic 4 of the lesson and re-read what happened to the team that
skipped this step.
