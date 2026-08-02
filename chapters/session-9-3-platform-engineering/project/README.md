# Project README: Extending the Golden Path for AI Teams

## Files

- `scenario.md` — the platform team's starting point (the Core exercise's
  adoption findings) and the five-item capability backlog they're
  deciding how to sequence. Read this first.
- `services.json` / `golden_path_capabilities.json` — the same data from
  the Core exercise, copied here so you can re-run the analyzer directly
  against this project's own files.
- `golden_path_adoption.py` — the Core exercise's reference solution,
  copied here so you can confirm the starting numbers yourself.
- `capability_backlog.json` — the five candidate capabilities, each with
  an estimated effort and a note on what it actually unlocks.
- `policy-worksheet.md` — the file you complete: sequence the backlog,
  decide where the `batch-job` fix fits, define success metrics, and work
  through a real scheduling trade-off.
- `policy-solution.md` — full reasoning and a model roadmap, once you've
  made a genuine attempt at the worksheet.

## Sample output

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

The whole point of this project: knowing `model-serving` is a capability
gap tells you *that* something needs to be built, not *what to build
first* or *how you'd know it worked*. `capability_backlog.json` hands you
five candidate items with real dependency structure — some are jointly
required, one is independent and cheap — and the task is to sequence them,
decide where the (separate, cheaper) `batch-job` fix fits, and define
metrics that would catch the lesson's worked scenario's actual mistake:
shipping something well-built and declaring victory without checking
whether the audience it was for ever adopted it.

## How to work through it

1. Run `golden_path_adoption.py` yourself against the given JSON files and
   confirm the starting numbers.
2. Read `scenario.md` in full, including the capability backlog table.
3. Fill in every `___FILL_ME___` in `policy-worksheet.md` — sequencing
   (Part 1), the `batch-job` question (Part 2), success metrics (Part 3),
   and the scheduling trade-off (Part 4).
4. Compare against `policy-solution.md` — it's full reasoning, not just an
   ordered list, and the comparison itself (where did your sequencing or
   your metrics agree or disagree, and why) is the actual learning
   outcome.

## Verifying the data

```
python -m py_compile golden_path_adoption.py
python golden_path_adoption.py services.json golden_path_capabilities.json
python -c "import json; json.load(open('capability_backlog.json')); json.load(open('services.json')); json.load(open('golden_path_capabilities.json'))"
```
