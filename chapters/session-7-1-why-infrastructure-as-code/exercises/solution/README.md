# Solution: Infrastructure Drift Detector

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `diff_keys(declared, observed)` | `(added, removed, common)` — three sets of resource names | Plain set arithmetic: `observed_names - declared_names` is added, `declared_names - observed_names` is removed, `&` is common. |
| `diff_resource(declared_res, observed_res)` | A list of `(field_path, declared_value, observed_value)` tuples for every field that differs | Walks the union of both dicts' top-level keys; for any key whose value is a dict on either side (e.g. `tags`), recurses one level and records differences as `"tags.cost-center"`. Everything else is a plain `!=` check. |
| `classify_severity(changes)` | `"DANGEROUS"` or `"COSMETIC"` | Scans the changes list for four specific patterns: `public_read` flipped to `True`, a `cidr`-named field gaining `"0.0.0.0/0"`, a `port`-named field gaining `22`, or a required tag (`team`/`cost-center`) present in declared but missing from observed. Any single match makes the whole resource `DANGEROUS`. |

## Sample input / output

Given this repo's `declared_infra.json` and `observed_state.json` (five
resources: a GPU node pool, a security group, a GPU quota request, an
artifact bucket, and a monitoring alarm), running:

```
python drift_detector.py declared_infra.json observed_state.json
```

produces:

```
Infrastructure Drift Report
===========================

+ ADDED (1)
  [DANGEROUS] snapshot-debug-vol (storage_bucket) -- untracked resource, no entry in declared_infra.json; missing required tags: team, cost-center

- REMOVED (1)
  [DANGEROUS] alarm-gpu-utilization (monitoring_alarm) -- declared resource is absent from observed state -- deleted or never created

~ MODIFIED (3)
  [DANGEROUS] bucket-model-artifacts (storage_bucket)
      public_read: declared=False  observed=True
  [DANGEROUS] gpu-pool-a100-prod (gpu_node_pool)
      count: declared=4  observed=6
      tags.cost-center: declared='cc-4471'  observed=None
  [DANGEROUS] sg-model-serving (security_group)
      allowed_cidrs: declared=['10.0.0.0/16']  observed=['10.0.0.0/16', '0.0.0.0/0']
      ingress_ports: declared=[443, 8443]  observed=[443, 8443, 22]

(unchanged: 1 resource(s))
---------------------------
Total findings: 5  |  Dangerous: 5  |  Cosmetic: 0
```

`gpu-quota-us-east-a100` is the one resource that's identical in both
files — it shows up in the "(unchanged: 1 resource(s))" count and nowhere
else in the report, exactly as it should: no drift, nothing to report.

## Why each finding is severity-tagged the way it is

- **`snapshot-debug-vol` (ADDED, DANGEROUS)** — a click-ops resource that
  exists in observed state with no corresponding entry in
  `declared_infra.json` at all, and carries no tags — nobody can say who
  owns it or which cost center should be billed for it. This is exactly
  the "it works on my cloud console" pattern the lesson describes: created
  by hand, tracked nowhere.
- **`alarm-gpu-utilization` (REMOVED, DANGEROUS)** — declared, but gone
  from observed state. A monitoring alarm silently disappearing is always
  worth flagging as dangerous by default: there's no way to tell, from the
  diff alone, whether it was deleted deliberately or by accident, and
  either way nobody is currently being alerted by it anymore.
- **`bucket-model-artifacts` (MODIFIED, DANGEROUS)** — `public_read`
  flipped from `False` to `True`. This is the single worst finding in the
  report: a bucket that's supposed to be private is now publicly
  readable, and this is exactly the kind of change a human skimming a
  console once a month could easily miss.
- **`gpu-pool-a100-prod` (MODIFIED, DANGEROUS)** — `count` changed from 4
  to 6 (possibly a legitimate scale-up during an incident) and its
  `cost-center` tag disappeared in the same change. The capacity change
  itself might be fine; the missing tag means nobody can currently
  attribute that capacity's cost to the right team, which is why it's
  still flagged.
- **`sg-model-serving` (MODIFIED, DANGEROUS)** — gained port `22` and CIDR
  `0.0.0.0/0`. SSH open to the entire internet on a GPU model-serving
  security group is a textbook "opened it to debug something, never
  closed it back up" story.

## Verifying this script and its data

```
python -m py_compile drift_detector.py
python drift_detector.py declared_infra.json observed_state.json
python -c "import json; json.load(open('declared_infra.json')); json.load(open('observed_state.json'))"
```

All three commands were run against this solution: `py_compile` produced
no output, running the script produced the report shown above verbatim,
and both JSON files parse cleanly with `json.load`.
