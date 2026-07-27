# Solution: Autoscaling Model-Serving on a Simulated Shared Cluster

**Session 6.6 — Week 6 Lab: Mini Build Day**

This is the fully corrected reference manifest set. Compare it against
[`codebase/exercises/week-06/session-6.6/`](../../../exercises/week-06/session-6.6/)
to see exactly what the two shipped bugs were and how each is fixed here.

## What's fixed relative to the exercise version

1. **`networkpolicy.yaml`** — the exercise version's `podSelector` reads
   `app: model-serverr` (one extra `r`), which matches zero real Pods. The
   policy still applies cleanly, still gets created, and silently protects
   nothing — no error anywhere, the exact same class of bug Session 5.2
   first introduced for Service selectors, one layer down at the network
   layer. Fixed here to `app: model-server`, matching both
   `model-server-v1-deployment.yaml` and `model-server-v2-deployment.yaml`.
2. **`model-server-v2-deployment.yaml`** — the exercise version ships with
   `replicas: 2`, which pushes this namespace's total requested
   `nvidia.com/gpu` to 4 (2 from v1 + 2 from v2), one over
   `resourcequota.yaml`'s `requests.nvidia.com/gpu: "3"` hard limit. Every
   individual file is still valid YAML; the bug only exists in the
   *relationship* between the Deployments and the quota, and only
   `validate_manifests.py`'s cross-object GPU-budget check (or a real
   cluster's admission controller, on whichever Deployment gets created
   last) surfaces it. Fixed here to `replicas: 1`, bringing the total back
   to exactly 3.

## No live cluster required

Every manifest here is validated the same way as the exercise version:
YAML-parseable (`python -c "import yaml; yaml.safe_load(...)"`) and
internally consistent (`validate_manifests.py`). There is no live
Kubernetes cluster wired up for this session — see the exercise README's
"A note on running this against a real cluster" section for what that
means and doesn't mean in practice.

## Running the validator

```
pip install pyyaml
python validate_manifests.py .
```

Expect all nine `PASS` lines.
