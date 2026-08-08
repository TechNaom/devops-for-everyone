# Solution: Deployment Drift Detector

## The four functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `find_drifted_pods(live_pods, declared)` | list of `{"pod_name", "deployment_name", "reason"}` | A live pod whose deployment_name matches a declared entry, but whose image and/or env dict differs from it exactly. |
| `find_orphaned_live_pods(live_pods, declared)` | list of live pod dicts | A live pod whose deployment_name has no matching declared entry at all. |
| `find_undeployed_declarations(live_pods, declared)` | list of declared dicts | A declared entry with no matching live pod anywhere. |
| `audit_drift(live_pods, declared)` | `{"drifted_pods": [...], "orphaned_live_pods": [...], "undeployed_declarations": [...]}` | A thin combinator — no logic of its own. |

## Sample output

```
$ python drift_detector.py declared_manifests.json live_pods.json
Deployment drift audit: corvus-desk-production

Drifted pods (2):
============================================================
  [corvus-retrieval-svc-7f9c-def34] deployment=corvus-retrieval-svc   drift=env
  [corvus-retrieval-svc-7f9c-ghi56] deployment=corvus-retrieval-svc   drift=image

Orphaned live pods (1):
============================================================
  [manual-debug-pod-000] deployment=manual-debug-pod -- no matching declaration

Undeployed declarations (1):
============================================================
  [corvus-cost-reporter] declared but no live pod is running

Audit verdict
============================================================
Total flagged issues: 4
(This cluster would fail the 'reproducible from a clean state' check.)
```

## Why each flagged case is flagged, and why the clean ones aren't

- **`corvus-retrieval-svc-7f9c-def34`** — the image matches the declared `1.4.0`, but `LOG_LEVEL` is `debug` instead of the declared `info`. This is exactly the shape of this chapter's own worked failure: a live hand-patch (someone bumped log verbosity while debugging) that was never written back to Git.
- **`corvus-retrieval-svc-7f9c-ghi56`** — the env matches, but the image is `1.3.2`, one version behind the declared `1.4.0`. A pod that never picked up the latest rollout — reported as drift regardless of *which* field disagrees, because "matches the declared config" is a single pass/fail test, not a partial-credit one.
- **`corvus-retrieval-svc-7f9c-abc12`** and **`corvus-tool-gateway-99a-xyz78`** are clean: both fields match their declared entries exactly.
- **`manual-debug-pod-000`** is orphaned — its `deployment_name` (`manual-debug-pod`) appears nowhere in `declared_manifests.json`. Something is running in the cluster that the GitOps source of truth has no record of at all — the sharpest version of drift, since there's no declared baseline to even compare it against.
- **`corvus-cost-reporter`** is undeployed — it's declared, but no live pod anywhere has that `deployment_name`. Git says this should be running; it isn't.

## Why this is the whole point of the exercise

- **"Drift" isn't one failure mode, it's three**, and each needs a different fix: a drifted pod needs its live config reverted to match Git (or the change committed properly); an orphaned pod needs to be identified and either declared or torn down; an undeployed declaration needs its rollout investigated (did it fail? was it never applied?). Collapsing all three into "things don't match" loses the information needed to actually fix any of them.
- **Dict equality is the right test for env drift**, not a subset check — `pod["env"] != entry["env"]` catches both an extra key the pod has that isn't declared and a value that disagrees, in one check.
- **The three checks are independent on purpose**, exactly like Session 12.1's registry auditor — a pod could in principle be both drifted *and* something else going on elsewhere in the fleet, and the report doesn't stop after the first hit.

## Verifying this script and its data

```
python -m py_compile drift_detector.py
python drift_detector.py declared_manifests.json live_pods.json
python -c "import json; json.load(open('declared_manifests.json')); json.load(open('live_pods.json'))"
```

All three commands were run against this solution with no errors.
