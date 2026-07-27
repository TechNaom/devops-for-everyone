# Solution: Deploy a Multi-Service App, Including a GPU-Requesting Worker

**Session 5.6 — Week 5 Lab: Mini Build Day**

This is the fully corrected manifest set for the exercise in
[`codebase/exercises/week-05/session-5.6/`](../../../exercises/week-05/session-5.6/).
As with every Kubernetes exercise in this program, these manifests are
designed to be syntactically valid, semantically correct YAML that would
apply cleanly to a real cluster (e.g. `minikube`/`kind` for local practice)
— they are reviewed and validated here, not claimed as tested against a
live one.

## The two fixes

**1. `frontend-service.yaml` — the selector mismatch.**

The exercise shipped with:

```yaml
spec:
  selector:
    app: frontend-web   # BUG: no Pod anywhere has this label
```

`frontend-deployment.yaml`'s Pod template stamps `app: frontend` (not
`frontend-web`) onto every Pod it creates. Because Kubernetes label
matching is an exact key/value match with no partial or prefix matching,
`app: frontend-web` matched precisely zero of the frontend Deployment's
Pods. The Service still creates successfully and is assigned a ClusterIP —
`kubectl apply` reports no error, `kubectl get svc frontend-svc` looks
completely normal — but `kubectl get endpoints frontend-svc` would show an
empty `ENDPOINTS` column, and any request routed to that Service simply
fails or hangs, because there is genuinely nothing behind it to forward
to. The fix is one line:

```yaml
spec:
  selector:
    app: frontend        # FIXED: matches the Deployment's Pod template
```

**2. `frontend-deployment.yaml` — the missing resources block.**

The exercise's `frontend` container had no `resources` field at all. With
no `requests` and no `limits`, the kubelet assigns that Pod QoS class
`BestEffort` — the class with the weakest guarantee of the three
(`Guaranteed`, `Burstable`, `BestEffort`), and the first class of Pods the
kubelet evicts when a node comes under memory pressure. Nothing about
this is visible in `kubectl apply` output either; it only shows up if you
run `kubectl describe pod <frontend-pod>` and read the `QoS Class` field,
or discover it the hard way during an actual node memory-pressure
incident. The fix adds an explicit `resources` block with both `cpu` and
`memory` under both `requests` and `limits`:

```yaml
resources:
  requests:
    cpu: "100m"
    memory: "128Mi"
  limits:
    cpu: "250m"
    memory: "256Mi"
```

This lands the Pod in QoS class `Burstable` (requests set, but requests
don't equal limits) rather than `Guaranteed` (which would require every
resource's request to exactly equal its limit) — a deliberate choice, not
an oversight: a user-facing web tier with genuinely bursty traffic is a
reasonable case for `Burstable`, reserving `Guaranteed`'s stricter,
no-headroom guarantee for the workload that actually needs it in this
build, which is `gpu-worker`.

## What was never broken

`gpu-worker-deployment.yaml` and `gpu-worker-service.yaml` were correct in
the exercise as shipped, and are unchanged here. Two details are worth
naming explicitly, since they're easy to get wrong even when nothing is
technically failing yet:

- `nvidia.com/gpu: "1"` appears under **both** `resources.requests` and
  `resources.limits`, with the identical value. GPUs are an extended
  resource with no compressible middle ground the way CPU has — a
  container either gets a whole GPU or it doesn't, so Kubernetes doesn't
  allow a GPU request and a GPU limit to disagree.
- Ordinary `cpu`/`memory` requests and limits are still set on the same
  container, alongside the GPU request. Asking for a GPU doesn't exempt a
  container from the ordinary resource-accounting story Session 5.4
  covered — a GPU-heavy inference container still needs a real memory
  ceiling, since the process running on that GPU is still an ordinary OS
  process with an ordinary memory footprint on the host.

## Confirming the fix

```
$ python validate_manifests.py .
Loaded 7 object(s) from .: 2 Deployment(s), 2 Service(s), 3 other.

  [PASS] (REQUIRED) Deployment selectors match their own Pod template
  [PASS] (REQUIRED) Service selectors match some Deployment's Pods
  [PASS] (REQUIRED) Every container has resources.requests and resources.limits
  [PASS] (REQUIRED) GPU requests equal GPU limits, wherever nvidia.com/gpu appears
  [PASS] (REQUIRED) At least one container requests nvidia.com/gpu

RESULT: PASS -- all required checks passed. This manifest set would apply
cleanly and behave as designed against a real cluster (e.g. minikube/kind
for local practice).
```

Both bugs are gone, and the GPU-specific checks — which were passing even
in the buggy version, since `gpu-worker` was never the broken half of this
build — still pass unchanged.
