# Exercise: Infrastructure Drift Detector

**Session:** 7.1 — Why Infrastructure as Code
**Format:** Self-paced, stdlib-only Python — no real cloud account or Terraform needed.

## The idea

A real `terraform plan` does exactly one thing underneath all its output:
it compares your declared configuration against what actually exists, and
tells you what's different. This exercise has you build a small, stripped-down
version of that comparison yourself — not against a real cloud API, but
against two JSON files: `declared_infra.json` (what infrastructure is
*supposed* to look like) and `observed_state.json` (a snapshot of what
actually exists right now). The gap between them is **configuration
drift**, and this script's job is to report it clearly: what was **added**
(click-ops resources nobody wrote down), what was **removed** (something
that was supposed to exist and is now gone), and what was **modified**
(a resource that exists in both but with different values) — and, for
modified resources, whether the change looks merely cosmetic or genuinely
dangerous.

## Files

- `declared_infra.json` — the source of truth: five resources a GPU
  platform team depends on (a GPU node pool, a security group, a GPU quota
  request, an artifact bucket, a monitoring alarm), each tagged with
  `team` and `cost-center`.
- `observed_state.json` — a snapshot of what the cloud provider's API
  actually reports right now. Compare it against `declared_infra.json` by
  eye first, before running anything, and see how many differences you can
  spot yourself.
- `drift_detector.py` — the script you'll complete. It loads both files,
  applies the drift logic, and prints a full report. Three `TODO`
  functions are left for you to fill in; everything else (loading,
  tag-checking, report printing, the CLI) is done for you.

## Your task

Open `drift_detector.py` and complete the three `TODO` functions:

1. `diff_keys(declared, observed)` — return the sets of resource names that
   were added, removed, and present in both files.
2. `diff_resource(declared_res, observed_res)` — for one resource present
   in both files, return every field (including nested fields like
   `tags.cost-center`) that differs between the declared and observed
   versions.
3. `classify_severity(changes)` — given the field-level changes for one
   resource, decide whether the drift is `"DANGEROUS"` (a security or
   cost-attribution risk: a flipped `public_read`, a newly-open
   `0.0.0.0/0` CIDR, a newly-open port 22, or a missing required tag) or
   `"COSMETIC"`.

Everything else — loading the JSON, building the full report, printing it,
the command-line entry point — is already wired up to call these three
functions. Once they're implemented correctly, running:

```
python drift_detector.py declared_infra.json observed_state.json
```

should print a full ADDED / REMOVED / MODIFIED report, with a severity tag
on every finding, plus a summary line.

## Sample output (from the reference solution)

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

Notice every one of the five findings here happens to be `DANGEROUS` under
this script's rules — a security group opened wider, a bucket made public,
a monitoring alarm silently deleted, an untagged resource that showed up
from nowhere, and a scaling change that also dropped its cost-center tag.
That's deliberate: this sample data is built to show that "modified" alone
doesn't tell you how worried to be — the *kind* of field that changed
does. (The Pro-path project has you design the policy for what happens
next — page someone immediately, or route to a weekly review.)

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-07/session-7.1/`](../../solutions/week-07/session-7.1/)
— run the reference `drift_detector.py` against the same two JSON files and
confirm your output matches line for line.

## Verifying it actually runs

```
python -m py_compile drift_detector.py
python drift_detector.py declared_infra.json observed_state.json
python -c "import json; json.load(open('declared_infra.json')); json.load(open('observed_state.json'))"
```

The first command should produce no output (syntactically valid). The
second should print the full report shown above, once your three `TODO`s
are implemented — no stack traces. The third confirms both JSON files
themselves are valid.
