# Solution: Golden-Path Adoption Analyzer

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `adoption_rate_by_type(services)` | A dict keyed by service type: `{"total", "on_golden_path", "adoption_pct"}` | One pass builds per-type counts with `dict.setdefault`; a second pass turns each count pair into a rounded percentage, guarding the (unused here, but real) divide-by-zero case. |
| `capability_gap_types(capabilities)` | A sorted list of service types the golden path doesn't support at all | Filters `supported_service_types` down to entries where `"supported"` is exactly `False`, independent of how many services of that type exist or how low their adoption is. |
| `classify_low_adoption(adoption_by_type, gap_types, threshold_pct)` | A dict of only the service types below `threshold_pct`, each labeled `"capability_gap"` or `"adoption_problem"` | For every type under the threshold, checks membership in `gap_types` first — if it's there, the platform genuinely can't serve this type yet (capability gap); if it's not there, the platform supports it and adoption is low anyway (adoption problem). Types at or above the threshold are dropped from the result entirely. |

## Sample input / output

Given this repo's `services.json` (25 services across `web`,
`model-serving`, `batch-job`, `data-pipeline`) and
`golden_path_capabilities.json` (`web`, `batch-job`, and `data-pipeline`
supported; `model-serving` explicitly not):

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

$ python golden_path_adoption.py services.json golden_path_capabilities.json 25
Golden-Path Adoption Report
============================
Overall: 14/25 services on the golden path (56.0%)

Adoption by service type:
  batch-job       1/5  (20.0%)
  data-pipeline   4/4  (100.0%)
  model-serving   0/6  (0.0%)  [NOT SUPPORTED BY GOLDEN PATH]
  web             9/10  (90.0%)

Low-adoption findings (below 25.0% adoption):
  - batch-job: 20.0% adoption (5 services) -- ADOPTION_PROBLEM
      FIX: this is a usability/awareness/trust problem, not a missing feature -- investigate why teams who COULD use it aren't.
  - model-serving: 0.0% adoption (6 services) -- CAPABILITY_GAP
      FIX: build the missing capability -- adoption cannot improve by asking teams to use something that doesn't support their workload.
```

Both commands were run against this solution to produce the output above
verbatim.

## Why each finding comes out the way it does

- **`web`, 90.0% — not a finding at all.** Nine of ten web services are on
  the golden path; it clears any reasonable threshold. This is the
  platform doing exactly what it's supposed to for the audience it was
  originally built for.
- **`data-pipeline`, 100.0% — not a finding at all.** Every data-pipeline
  service is on the golden path. Full adoption, full stop.
- **`batch-job`, 20.0% — `ADOPTION_PROBLEM`.** `golden_path_capabilities.json`
  marks `batch-job` as `"supported": true` — a CronJob template genuinely
  exists. But its notes flag the real issue: onboarding requires a manual
  platform-team ticket instead of self-service, which is exactly the kind
  of friction that pushes teams to keep their own bespoke batch scripts
  even when a supported option technically exists. Building a *second*
  batch-job template wouldn't fix this — the capability is already there;
  the paved road itself needs to get easier to actually use.
- **`model-serving`, 0.0% — `CAPABILITY_GAP`.** Every single model-serving
  service is on a bespoke setup, and `golden_path_capabilities.json`
  explains exactly why: no GPU node-pool request flow, no model-artifact
  mounting, a health check that assumes a fast HTTP response instead of a
  warm-up period. This is the lesson's worked scenario made concrete —
  telling these teams to "just use the platform" fixes nothing, because
  the platform genuinely cannot do what they need yet.

The distinction matters operationally: a platform team that reads this
report and spends a quarter promoting the batch-job CronJob template
harder would be solving the wrong problem for `batch-job` (it's a
process-friction issue, not an awareness issue per se) and doing nothing
at all for `model-serving`, where no amount of promotion changes the fact
that the capability doesn't exist. Two different findings, two different
roadmap items — which is exactly why `classify_low_adoption` keeps them
labeled separately instead of collapsing them into one "low adoption"
bucket.

## Verifying this script and its data

```
python -m py_compile golden_path_adoption.py
python golden_path_adoption.py services.json golden_path_capabilities.json
python golden_path_adoption.py services.json golden_path_capabilities.json 25
python -c "import json; json.load(open('services.json')); json.load(open('golden_path_capabilities.json'))"
```

All commands were run against this solution to produce the output above.
