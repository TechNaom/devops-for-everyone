# Exercise: Deploy a Multi-Service App, Including a GPU-Requesting Worker

**Session 5.6 — Week 5 Lab: Mini Build Day**
**Format:** Read-and-reason (Docker/cluster optional) — ~45–60 minutes
**Files provided here:** `namespace.yaml`, `configmap.yaml`, `secret.yaml`, `frontend-deployment.yaml`, `frontend-service.yaml`, `gpu-worker-deployment.yaml`, `gpu-worker-service.yaml`, `validate_manifests.py`

---

## Why this exercise

Every prior exercise this week tested one Kubernetes object type in isolation: a Pod/Deployment/Service triangle (5.1–5.2), a ConfigMap-and-Secret wiring bug (5.3), and whatever 5.4 and 5.5 put in front of you on resource scheduling and debugging. Today's build is the synthesis — one small, coherent multi-service application, using every object type from the week at once, the kind of manifest set a real platform team actually reviews and applies.

There's no `project/` folder for this session — this manifest set *is* the week's capstone, in the same spirit as Session 3.6's CI lab and Session 4.6's container-build lab.

## A note on running this against a real cluster

There is no live cluster wired up for this exercise. Every manifest here is designed to be **syntactically valid, semantically correct Kubernetes YAML** — reviewed and reasoned about, and checked with the included `validate_manifests.py` script — rather than claimed as tested against a live cluster. If you have access to one (`kind`, `minikube`, a cloud sandbox), you're strongly encouraged to actually `kubectl apply -f .` this whole directory and confirm your diagnosis with `kubectl get endpoints` and `kubectl describe pod` — that's the best way to build real intuition for exactly the failure modes below. But the exercise is fully completable by reading the YAML and running the validation script alone. (A real cluster is also the only way to see the GPU scheduling actually happen — `nvidia.com/gpu` is an extended resource that only a node with a GPU device plugin installed can actually satisfy; on a plain `kind`/`minikube` cluster with no GPU, the `gpu-worker` Pod will sit `Pending` forever, which is itself the expected, correct behavior for a manifest that's honestly asking for a resource that doesn't exist on that cluster.)

## What you're building

A small multi-service app in its own `mini-build-day` namespace:

- **`frontend`** — a Deployment (2 replicas) and a Service in front of it, representing the public-facing part of the app.
- **`gpu-worker`** — a Deployment (1 replica) and a Service in front of it, representing a simulated inference worker that requests `nvidia.com/gpu: 1`.
- **`app-config`** — a ConfigMap holding non-sensitive settings (`LOG_LEVEL`, `MODEL_NAME`, `REQUEST_TIMEOUT_MS`) both services read via `envFrom`.
- **`app-secrets`** — a Secret holding one sensitive value (`INFERENCE_API_KEY`) both services read via `env`/`secretKeyRef`.

**This manifest set, as shipped, has two real, intentional bugs in it.** They're not typos designed to be hard to spot — they're the exact two failure modes this week's lessons named as the ones that actually bite real teams, and your job is to find and fix both.

## The tasks

### Task 1 — Run the validator first, before reading anything

```
pip install pyyaml   # if you don't already have it
python validate_manifests.py .
```

Read its output closely. It should report two `FAIL`s. Don't fix anything yet — first, predict in your own words, from the printed messages alone, what's actually wrong with each one and why a real cluster wouldn't immediately error on it.

### Task 2 — Find and understand the selector bug

Open `frontend-deployment.yaml` and `frontend-service.yaml` side by side. Compare, label by label:

- `frontend-deployment.yaml`'s `spec.selector.matchLabels`
- `frontend-deployment.yaml`'s `spec.template.metadata.labels` (what's actually stamped onto every Pod this Deployment creates)
- `frontend-service.yaml`'s `spec.selector`

Write down, in your own words, which two of those three actually need to match for `frontend-svc` to have any Endpoints at all — and confirm they currently don't. This is the exact "created successfully, zero Endpoints, nothing errors" bug Session 5.2 covers.

### Task 3 — Find and understand the missing-resources bug

Open `frontend-deployment.yaml`'s container spec and compare it against `gpu-worker-deployment.yaml`'s. One of the two has a `resources` block with both `requests` and `limits`; one doesn't. Explain, in your own words, what QoS class a Pod with no `resources` block at all gets by default, and why that matters the first time this node comes under memory pressure — Session 5.4's territory.

### Task 4 — Fix both bugs

Fix `frontend-service.yaml`'s selector so it actually matches `frontend-deployment.yaml`'s Pod template labels. Add a `resources` block (both `requests` and `limits`, both `cpu` and `memory`) to `frontend-deployment.yaml`'s container. Don't touch `gpu-worker-deployment.yaml` or `gpu-worker-service.yaml` — they're correct as shipped, and are your reference for what "done well" looks like on the Deployment+Service pair you're fixing.

### Task 5 — Re-run the validator and confirm every check passes

```
python validate_manifests.py .
```

You should see five `PASS` lines, including the two GPU-specific checks (`nvidia.com/gpu` present, and request/limit equal) which were passing the whole time — the GPU worker was never the buggy half of this build.

## Debug the Reasoning

Suppose someone applies this exact manifest set, unfixed, to a real cluster. `kubectl apply -f .` reports every object created successfully. `kubectl get deployments` shows both Deployments at their desired replica count. Nothing in that output tells you either bug exists. Using this session's "done well vs. done technically" framing: what specific `kubectl` commands would you actually need to run to *notice* each of the two bugs, and why doesn't `kubectl apply`'s own success output catch either one?

*Hint:* one bug only shows up in `kubectl get endpoints frontend-svc` (an empty `ENDPOINTS` column) or `kubectl describe svc frontend-svc`; the other only shows up in `kubectl describe pod <frontend-pod>` under the `QoS Class` field, or by noticing which Pods a real node evicts first under memory pressure. Neither one is a `kubectl apply` error, which is exactly why both are the kind of bug that survives into a real deployment.

## What "done" looks like

- You can explain, in your own words, why each of the two shipped bugs produces no error message anywhere in normal `kubectl apply`/`kubectl get` output.
- `frontend-service.yaml`'s selector matches `frontend-deployment.yaml`'s Pod template labels exactly.
- `frontend-deployment.yaml`'s container has an explicit `resources.requests` and `resources.limits`, both with `cpu` and `memory`.
- `gpu-worker-deployment.yaml` is unchanged, and you can explain why its `nvidia.com/gpu` request appears identically under both `requests` and `limits`.
- `python validate_manifests.py .` prints five `PASS` lines and exits `0`.

## Checking your work

Compare your fixed manifests against the worked reference in [`codebase/solutions/week-05/session-5.6/`](../../../solutions/week-05/session-5.6/), which includes the fully corrected manifest set plus the same `validate_manifests.py`, confirmed passing.

## Pro path

See this session's Pro path challenge in the chapter itself: extend `validate_manifests.py` with one additional, genuinely useful check of your own design — for instance, flagging a container image tag of `latest` (Week 4's tagging discipline, applied here), or flagging a Deployment with `replicas: 1` and no `PodDisruptionBudget` for a workload that claims to be user-facing.
