# Solution: Quota Gatekeeper

Reference implementation for [`codebase/exercises/week-06/session-6.5/`](../../../exercises/week-06/session-6.5/).

## Run it

```
python -m py_compile quota_checker.py       # no output = syntactically valid
python -c "import yaml; yaml.safe_load(open('quota_manifests.yaml'))"   # no output = valid YAML
python quota_checker.py quota_manifests.yaml pending_pods.json
```

## What the four completed functions do

- `parse_quantity(value)` — returns `float(value)` directly for an
  int/float; for a string, strips a trailing `"Gi"` if present, then
  converts to `float`.
- `check_limit_range(pod, limit_max)` — checks the pod's own cpu,
  memory_gi, and gpu against the namespace's LimitRange `max`, independent
  of anything else in the namespace. Returns `(True, [])` if nothing is
  capped or nothing exceeds its cap; otherwise `(False, [violation, ...])`.
- `check_resource_quota(pod, quota_used, quota_hard)` — checks whether
  `quota_used[key] + pod[key]` would exceed `quota_hard[key]` for cpu,
  memory_gi, and gpu, plus whether `quota_used["pods"] + 1` would exceed
  `quota_hard["pods"]`.
- `admit_pending_pods(namespaces, pods)` — loops over pods in order,
  running `check_limit_range` first (rejecting immediately on failure,
  without ever consulting quota), then `check_resource_quota`. On success,
  mutates `quota_used` in place so later pods see reduced headroom.

## Expected output against the sample data

Against `quota_manifests.yaml` (two namespaces, `research` and
`inference-serving`, each hard-capped at 4 GPUs / 16 cpu / 64Gi memory / 10
pods) and `pending_pods.json` (7 pods, processed in file order):

```
Quota Gatekeeper -- admission report
============================================================
  [ADMITTED] research          finetune-large     (cpu=4, mem=16Gi, gpu=1)
  [REJECTED] research          finetune-huge      (cpu=6, mem=24Gi, gpu=2)
             -> would push requests.cpu to 20.0 but ResourceQuota hard cap is 16.0 (already using 14.0)
             -> would push requests.memory to 80.0 but ResourceQuota hard cap is 64.0 (already using 56.0)
             -> would push requests.nvidia.com/gpu to 6.0 but ResourceQuota hard cap is 4.0 (already using 4.0)
  [ADMITTED] research          eval-job           (cpu=2, mem=8Gi)
  [REJECTED] research          tiny-sidecar-test  (cpu=1, mem=2Gi)
             -> would push requests.cpu to 17.0 but ResourceQuota hard cap is 16.0 (already using 16.0)
             -> would push requests.memory to 66.0 but ResourceQuota hard cap is 64.0 (already using 64.0)
  [ADMITTED] inference-serving serve-llm-a        (cpu=4, mem=16Gi, gpu=1)
  [ADMITTED] inference-serving serve-llm-b        (cpu=4, mem=16Gi, gpu=1)
  [REJECTED] inference-serving monster-pod        (cpu=8, mem=32Gi, gpu=2)
             -> requests cpu=8 but namespace LimitRange max cpu=4.0 (per-pod ceiling, independent of quota)
             -> requests memory=32 but namespace LimitRange max memory=16.0 (per-pod ceiling, independent of quota)
             -> requests nvidia.com/gpu=2 but namespace LimitRange max nvidia.com/gpu=1.0 (per-pod ceiling, independent of quota)
------------------------------------------------------------
  Total: 7  |  Admitted: 4  |  Rejected: 3

Final quota usage per namespace:
  research:
    cpu:       16.0/16.0
    memory_gi: 64.0/64.0
    gpu:       4.0/4.0
    pods:      8/10
  inference-serving:
    cpu:       14.0/16.0
    memory_gi: 56.0/64.0
    gpu:       4.0/4.0
    pods:      6/10
```

`finetune-huge` and `tiny-sidecar-test` are both rejected purely by
`research`'s cumulative ResourceQuota — note that `tiny-sidecar-test` is
genuinely tiny (1 cpu, 2Gi memory, no GPU) and still gets rejected, purely
because the namespace's cpu/memory headroom was already exhausted by pods
admitted ahead of it. `monster-pod` fails at the LimitRange stage instead —
a single pod's own shape exceeds the namespace's per-pod ceiling, so
`check_resource_quota` is never even reached for it.

## Verified

Actually run and confirmed against this exact `quota_manifests.yaml` and
`pending_pods.json` — output reproduced above is the real output of this
script, not a hypothetical.
