# Exercise: Golden-Path Adoption Analyzer

**Session:** 9.3 — Platform Engineering
**Format:** Self-paced, stdlib-only Python — no real cloud account or platform needed.

## The idea

This chapter's whole point is that a platform's value is measured by actual
adoption, not by how elegant its abstraction looks in a design doc — and
that low adoption for a given service type can mean two very different
things that call for two very different fixes. This exercise has you build
a small analyzer that takes a snapshot of internal services
(`services.json`) and the platform's declared capabilities
(`golden_path_capabilities.json`) and computes adoption rate by service
type, specifically distinguishing:

- **Capability gap** — the golden path doesn't support this service type
  at all. No amount of "just use the platform" messaging fixes this; the
  platform team has to go build the missing capability first.
- **Adoption problem** — the golden path *does* support this service type,
  but teams aren't using it anyway. That's a usability, awareness, or
  trust problem with the paved road itself, not a missing feature.

## Files

- `services.json` — 25 internal services across four service types (`web`,
  `model-serving`, `batch-job`, `data-pipeline`), each tagged with its
  team and whether it's on the platform's golden path or a bespoke setup.
- `golden_path_capabilities.json` — which service types the golden path
  currently supports, with a short note on what's missing where it
  doesn't.
- `golden_path_adoption.py` — the script you'll complete. It loads both
  files, computes the report, and prints it. Three `TODO` functions are
  left for you to fill in; loading, CLI parsing, and report printing are
  done for you.

## Your task

Open `golden_path_adoption.py` and complete the three `TODO` functions:

1. `adoption_rate_by_type(services)` — return a dict keyed by service
   type, with total service count, count on the golden path, and adoption
   percentage (rounded to 1 decimal place) for each.
2. `capability_gap_types(capabilities)` — return a sorted list of service
   types the golden path does not support at all (`"supported": false`).
3. `classify_low_adoption(adoption_by_type, gap_types, threshold_pct)` —
   for every service type below the adoption threshold, classify it as
   `"capability_gap"` (in `gap_types`) or `"adoption_problem"` (not in
   `gap_types`, i.e. supported but still under-adopted).

Once all three are implemented, running:

```
python golden_path_adoption.py services.json golden_path_capabilities.json
```

should print a full adoption report with per-type numbers and low-adoption
findings, each labeled with the correct classification and a matching fix.

## Sample output (from the reference solution)

```
$ python golden_path_adoption.py services.json golden_path_capabilities.json
Golden-Path Adoption Report
============================
Overall: 14/25 services on the golden path (56.0%)

Adoption by service type:
  batch-job       1/5  (20.0%)
  data-pipeline   4/4  (100.0%)
  model-serving   0/6  (0.0%)  [NOT SUPPORTED BY GOLDEN PATH]
  web             9/10  (90.0%)

Low-adoption findings (below 50.0% adoption):
  - batch-job: 20.0% adoption (5 services) -- ADOPTION_PROBLEM
      FIX: this is a usability/awareness/trust problem, not a missing feature -- investigate why teams who COULD use it aren't.
  - model-serving: 0.0% adoption (6 services) -- CAPABILITY_GAP
      FIX: build the missing capability -- adoption cannot improve by asking teams to use something that doesn't support their workload.
```

Notice `web` (90%) and `data-pipeline` (100%) don't show up in the
low-adoption findings at all — they clear the 50% threshold and the report
correctly leaves them out. `model-serving` is at 0% specifically because
`golden_path_capabilities.json` marks it `"supported": false` — this is
exactly the scenario from the lesson's worked example: an ML team that
never actually got a working paved road, not one that simply chose not to
use a perfectly good one. `batch-job` is a different story: it's marked
`"supported": true` in the capabilities file (a CronJob template exists),
but adoption is still only 20% — this is a real usability problem worth
investigating on its own, and lumping it in with `model-serving`'s
capability gap would send the platform team to fix the wrong thing.

Try a stricter threshold to see the boundary move:

```
$ python golden_path_adoption.py services.json golden_path_capabilities.json 25
```

`batch-job` (20.0%) still appears; `web` and `data-pipeline` still don't —
the classification logic doesn't change, only which types clear the bar.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-09/session-9.3/`](../../solutions/week-09/session-9.3/)
— run the reference `golden_path_adoption.py` against the same files and
confirm your output matches exactly.

## Verifying it actually runs

```
python -m py_compile golden_path_adoption.py
python golden_path_adoption.py services.json golden_path_capabilities.json
python golden_path_adoption.py services.json golden_path_capabilities.json 25
```

The first command should produce no output (syntactically valid). The
other two should each print a full report once your three `TODO`s are
implemented — no stack traces.
