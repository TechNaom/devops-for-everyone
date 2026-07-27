# Exercise: Autoscaling Model-Serving on a Simulated Shared Cluster

**Session 6.6 — Week 6 Lab: Mini Build Day**
**Format:** Read-and-reason (cluster optional) — ~45–60 minutes
**Files provided here:** `namespace.yaml`, `resourcequota.yaml`, `priorityclass.yaml`, `networkpolicy.yaml`, `pvc.yaml`, `storageclass.yaml`, `model-server-v1-deployment.yaml`, `model-server-v2-deployment.yaml`, `model-server-service.yaml`, `hpa.yaml`, `validate_manifests.py`

---

## Why this exercise

Every prior exercise this week tested one Kubernetes production-scale concern in isolation: NetworkPolicy and the CNI (6.1), PV/PVC/StorageClass (6.2), HPA-driven autoscaling (6.3), a canary v1/v2 split behind one Service (6.4), and Namespace/ResourceQuota/PriorityClass multi-tenancy (6.5). Today's build is the synthesis — one coherent manifest set, in one namespace, using every one of those object types at once, the kind of thing a real platform team running shared GPU infrastructure actually reviews and applies.

There's no `project/` folder for this session — this manifest set *is* the week's capstone, in the same spirit as Session 5.6's multi-service lab one week ago, and Session 3.6's CI lab and Session 4.6's container-build lab before that.

## A note on running this against a real cluster

There is no live cluster wired up for this exercise. Every manifest here is designed to be **syntactically valid, semantically correct Kubernetes YAML** — reviewed and reasoned about, and checked with the included `validate_manifests.py` script — rather than claimed as tested against a live cluster. If you have access to one, you're strongly encouraged to actually `kubectl apply -f .` this whole directory. But be aware of what won't actually work on a plain `kind`/`minikube` cluster with none of the following installed: a NetworkPolicy-enforcing CNI (Calico, Cilium — not every CNI enforces `NetworkPolicy` at all), a storage backend whose StorageClass actually supports `ReadOnlyMany`, a GPU device plugin (without one, both `model-server` Deployments will sit `Pending` forever — the honest, correct behavior for a manifest asking for hardware that isn't there), and a custom-metrics adapter exposing `requests_in_flight` (without it, the HPA will exist but never actually scale). This manifest set documents the *shape* of a production-scale build; it is not a claim that every one of these features works out of the box on a bare cluster.

## What you're building

One `inference-lab` namespace, shared by a stable model-serving path and a canary:

- **`inference-lab`** — the Namespace every other object lives in.
- **`inference-lab-quota`** — a ResourceQuota capping this tenant's slice of the cluster, including `requests.nvidia.com/gpu: "3"`.
- **`inference-high-priority` / `inference-canary-priority`** — two PriorityClasses, so the stable v1 path preempts before the canary does under GPU contention.
- **`model-server-allow-gateway-only`** — a NetworkPolicy restricting inbound traffic to `model-server` Pods to only Pods labeled `role: gateway`.
- **`fast-model-storage`** — a StorageClass, and **`model-weights-pvc`** — a `ReadOnlyMany` PVC mounted by both model-server versions instead of baking model weights into the image.
- **`model-server-v1`** (2 replicas) and **`model-server-v2`** (1 replica, canary) — Deployments behind one shared **`model-server-svc`** Service, approximating a canary split via replica ratio.
- **`model-server-v1-hpa`** — an HPA targeting only the stable v1 Deployment, scaling on a custom `requests_in_flight` metric, never the canary.

**This manifest set, as shipped, has two real, intentional bugs in it.** They're not typos designed to be hard to spot — they're the exact two failure modes this week's lessons named as the ones that actually bite real teams, and your job is to find and fix both.

## The tasks

### Task 1 — Run the validator first, before reading anything

```
pip install pyyaml   # if you don't already have it
python validate_manifests.py .
```

Read its output closely. It should report two `FAIL`s. Don't fix anything yet — first, predict in your own words, from the printed messages alone, what's actually wrong with each one and why a real cluster wouldn't immediately error on either.

### Task 2 — Find and understand the NetworkPolicy bug

Open `networkpolicy.yaml` and compare its `spec.podSelector.matchLabels` against the `app` label actually stamped onto Pods by `model-server-v1-deployment.yaml` and `model-server-v2-deployment.yaml`'s `spec.template.metadata.labels`. Write down, character-for-character, what's different — this is Session 5.2's Service-selector mismatch bug, one layer down at the network layer: a NetworkPolicy whose selector matches zero real Pods is created successfully and enforces nothing, with no error anywhere.

### Task 3 — Find and understand the GPU-quota bug

Add up every `resources.requests.nvidia.com/gpu` value across **all** replicas of **both** `model-server-v1` and `model-server-v2` (replicas × per-Pod GPU request, summed across both Deployments), then compare that total against `resourcequota.yaml`'s `hard.requests.nvidia.com/gpu`. Explain, in your own words, what happens at admission time when the total requested by a namespace's workloads exceeds its ResourceQuota, and why this specific bug is invisible from reading any single Deployment file in isolation — it only exists in the *relationship* between two Deployments and the quota.

### Task 4 — Fix both bugs, then re-validate

Fix `networkpolicy.yaml`'s `podSelector` so it actually matches `app: model-server`. Fix `model-server-v2-deployment.yaml`'s replica count so the namespace's total requested GPUs fit within the quota's `requests.nvidia.com/gpu: "3"` (v1 already uses 2 GPUs at its shipped replica count). Don't touch `model-server-v1-deployment.yaml`, `resourcequota.yaml`, `priorityclass.yaml`, `pvc.yaml`, `storageclass.yaml`, `model-server-service.yaml`, or `hpa.yaml` — they're correct as shipped. Then run:

```
python validate_manifests.py .
```

You should see nine `PASS` lines.

## Debug the Reasoning

Suppose someone applies this exact manifest set, unfixed, to a real cluster. `kubectl apply -f .` reports every object created successfully. Nothing in that output tells you either bug exists. Using this session's "done well vs. done technically" framing: what specific `kubectl` commands would you actually need to run to *notice* each of the two bugs, and why doesn't `kubectl apply`'s own success output catch either one?

*Hint:* the NetworkPolicy bug only shows up by comparing `kubectl get networkpolicy model-server-allow-gateway-only -o yaml`'s `podSelector` against `kubectl get pods --show-labels` by hand, or by actually testing connectivity from a non-gateway Pod and noticing it's unexpectedly allowed through; the quota bug only shows up when the *last* Deployment applied is rejected with a `exceeded quota` admission error — which Deployment that is depends purely on apply order, not on which one is "wrong."

## What "done" looks like

- You can explain, in your own words, why each of the two shipped bugs produces no error message anywhere in normal `kubectl apply` output for the *first* object involved.
- `networkpolicy.yaml`'s `podSelector` matches `app: model-server` exactly, covering both model-server Deployments' Pods.
- The namespace's total requested `nvidia.com/gpu` across both Deployments' replicas is exactly 3, matching the ResourceQuota's hard ceiling.
- `model-server-v1-deployment.yaml`, the ResourceQuota, and the PriorityClasses are unchanged, and you can explain why v1 sits on the higher-priority class while v2 sits on the lower one.
- `python validate_manifests.py .` prints nine `PASS` lines and exits `0`.

## Checking your work

Compare your fixed manifests against the worked reference in [`codebase/solutions/week-06/session-6.6/`](../../../solutions/week-06/session-6.6/), which includes the fully corrected manifest set plus the same `validate_manifests.py`, confirmed passing.

## Pro path

See this session's Pro path challenge in the chapter itself: extend `validate_manifests.py` with one additional, genuinely useful check of your own design — for instance, flagging a NetworkPolicy with no matching Deployment at all (rather than just a selector mismatch), or flagging a canary Deployment that shares a PriorityClass with its stable counterpart instead of sitting strictly lower.
