# Project README: M3 Build

## Files

- `scenario.md` — the setup: build corvus-desk's (or your own capstone's)
  M3 milestone — observability, security verification, and hard
  cost attribution. Read this first.
- `m3-build-worksheet.md` — the file you complete: observability
  (Part 1), security (Part 2), cost attribution (Part 3), and
  pressure-testing M3 at scale (Part 4).
- `m3-build-solution.md` — corvus-desk's own M3 build, described
  completely.

## The core tension this project is built around

The Core exercise's auditor checks freshness readings and a usage log
that already exist. This project asks you to build the actual metric
pipeline, the alert, the security verification, and the cost-attribution
fix — and to trace at least one real gap to its source rather than
patching around it.

## How to work through it

1. Read `scenario.md` in full.
2. Build M3 for your own capstone (or corvus-desk).
3. Fill in every `___FILL_ME___` in `m3-build-worksheet.md` with what you
   actually built and measured.
4. Compare against `m3-build-solution.md`.

## Verifying M3 is actually done

Run the Core exercise's checks against your own freshness data and usage
log. If your attribution rate isn't exactly 100%, that's real signal —
trace it to its source before considering M3 complete, the same way this
chapter's reference build did.
