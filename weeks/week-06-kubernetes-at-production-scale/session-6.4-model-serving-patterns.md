# Session 6.4: Model Serving Patterns

**Week:** 6 — Kubernetes at Production Scale
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Sessions 6.1–6.3 covered how Kubernetes gets network packets between Pods, keeps data alive across Pod restarts, and scales the number of replicas up and down under load. All of that machinery treats a Pod as a Pod — a process behind a Service, autoscaled like anything else. A model-serving workload is happy to run on top of all of it, and it needs every bit of it. But if you stop there — "it's a container, I put it behind a Deployment and a Service, done" — you will build something that technically runs and quietly performs badly, wastes GPU spend, and rolls out new model versions with none of the safety net a code deploy gets by default.

This chapter is about the specific list of things that are true about serving a model that are not true about serving a typical stateless API, and about the three serving platforms — KServe, Triton Inference Server, and Seldon Core — that exist specifically because teams kept re-solving the same list of problems on top of raw Deployments and Services, and eventually standardized the solution instead.

---

## Part 1: Why Serving a Model Is Not "Just a Deployment"

Put a normal stateless API behind a Deployment and a Service and you're basically done — Session 5.2's object model, unchanged. A model-serving workload adds five concerns that a typical CRUD API simply doesn't have, and each one breaks a Kubernetes default that was never designed with a model in mind.

**1. Model loading time and warm-up.** A typical container starts in a second or two — the process forks, binds a port, starts accepting connections. A model-serving container has to load potentially tens of gigabytes of weights into RAM (and often onto a GPU) before it can serve a single correct prediction. For a large model, that can take anywhere from several seconds to several minutes. Kubernetes' default readiness behavior — mark the Pod Ready as soon as the process is listening on a port — is actively wrong here: a model server that opens its port before the weights are loaded will accept a request and either hang, crash, or (worse) return garbage from a partially initialized model. Getting this right means a readiness probe that checks "have I actually finished loading and can I run a real inference," not just "is something listening on the port" — and it means autoscaling and rolling-update logic (Session 6.3) has to account for the fact that a brand-new replica is not immediately useful the moment it exists.

**2. Dynamic batching.** A GPU is dramatically more efficient running one batch of 16 requests through a model than running 16 separate batches of 1 — the fixed overhead of a forward pass is largely independent of batch size up to a point, so batching multiple concurrent requests together multiplies effective throughput on the same hardware. A normal web API has no equivalent concept: each HTTP request is handled independently, and there's no value in artificially delaying one request to bundle it with another. A model server that wants to use its GPU efficiently has to do the opposite of what a normal API does — deliberately hold requests for a short window to see if others arrive, then process them together. Part 2 covers this mechanism concretely.

**3. Multi-model serving on shared hardware.** GPUs are expensive, and a single model frequently doesn't saturate one — running one GPU per model, one-to-one, is often a huge waste of expensive hardware sitting mostly idle. Real serving platforms support loading several models onto one running server process (sharing the GPU, the process, and the memory-management logic), which a plain "one container, one image, one process" Deployment has no native concept of at all.

**4. Versioned rollout that isn't just a code deploy.** Rolling out a new *version of a model* is a different risk profile than rolling out a new *version of code*. Code either works or it doesn't, and most regressions are deterministic and show up immediately in logs or error rates. A new model version can be syntactically perfect — the container starts, the health check passes, requests get 200 responses — and still be *worse*: subtly different predictions, a regression on a specific slice of traffic, a drift in output distribution that no HTTP-level metric catches. A standard Kubernetes rolling update (Session 5.2/6.3) has no concept of "compare prediction quality between the old and new version before finishing the rollout" — it only knows whether the process is healthy, not whether it's *right*.

**5. Protocol standardization.** Every ML framework historically shipped its own serving story with its own request/response shape — a TensorFlow Serving client library looks nothing like a PyTorch TorchServe client, which looks nothing like a scikit-learn pickle-loader someone wrote in an afternoon. A platform team supporting models from five different frameworks ends up maintaining five incompatible client integrations for what should be the same underlying operation: "send tensors in, get tensors out." Standardizing on one wire protocol — regardless of what framework produced the model — means client code, gateways, and observability tooling only need to speak one language.

**None of these five problems is solved by Kubernetes primitives alone.** Each one is exactly why a dedicated model-serving layer — KServe, Triton, or Seldon Core, Part 3 — exists *on top of* Kubernetes rather than being reinvented by hand inside every team's own Deployment YAML.

---

## Part 2: Dynamic Batching, Concretely

Dynamic batching is the mechanism that turns "many concurrent requests" into "fewer, larger, more GPU-efficient batches," and it works by trading a small, bounded amount of added latency for a large gain in throughput.

The mechanism has exactly two knobs:

- **`max_batch_size`** — the largest number of requests the server will group into one batch. Once a batch reaches this size, it's dispatched to the model immediately — there's no reason to wait for more.
- **`max_queue_delay` (a max wait window)** — the longest amount of time the *oldest* request currently waiting is allowed to sit before the server gives up waiting for the batch to fill up and dispatches whatever it currently has, even if that's fewer requests than `max_batch_size`.

A batch is dispatched the instant **either** condition is met — whichever happens first. This is the whole trade-off in one sentence: **a larger `max_batch_size` and a longer `max_queue_delay` improve GPU efficiency (more work done per fixed unit of per-batch overhead) but increase the worst-case latency a single unlucky request can experience** — a request that arrives right after a batch just closed has to wait for the entire wait window before its own batch even starts processing.

```
Requests arrive:      r1    r2  r3      r4                  r5
Time (ms):            0     3   5       40                  95

max_batch_size=4, max_queue_delay=20ms:

  Batch A: [r1, r2, r3] -- only 3 requests arrived by the 20ms deadline
           (oldest, r1, hit its wait limit at t=20ms; dispatch now,
            don't wait for a 4th that hasn't shown up)
  Batch B: [r4]         -- r4 arrives alone at t=40, waits its full
                            20ms window with nothing else arriving,
                            dispatched at t=60 with just itself
  Batch C: [r5]         -- same story, dispatched at t=115
```

Notice what this example makes concrete: batching helps the most exactly when traffic is bursty — several requests genuinely overlapping in time get grouped and processed together, multiplying GPU throughput for that burst. It helps least (and costs the most in added latency, for no batching benefit) when requests arrive in isolation, each one paying the full wait window with nobody to share a batch with. **Tuning `max_queue_delay` is therefore a direct trade-off against your system's real traffic pattern and latency budget** — a low-traffic, latency-sensitive endpoint should keep the window tiny (or disable batching outright), while a high-throughput, latency-tolerant batch-inference workload can afford a much longer window in exchange for dramatically better GPU utilization. This session's exercise builds exactly this simulator, so you can see the throughput/latency trade-off in real numbers instead of just as a description.

---

## Part 3: KServe, Triton, and Seldon Core — a High-Level Comparison

All three of these platforms exist to solve Part 1's five problems in a standardized, reusable way instead of every team rebuilding some version of them by hand. They overlap significantly, and real production stacks frequently combine pieces of more than one (Triton commonly runs *underneath* KServe, for instance, as the actual serving runtime).

**KServe** is Kubernetes-native by design. It's built on top of Knative Serving, and its core API surface is a Custom Resource Definition called `InferenceService` — you describe a model (its storage location, its framework, resource requests) as one declarative object, and KServe's controllers handle provisioning the Deployment, Service, autoscaling (including scale-to-zero when idle, inherited from Knative), and — directly relevant to Part 4 — traffic splitting between multiple model versions as a first-class field on the same object. Because it's built on standard Kubernetes CRDs and controllers, it fits naturally into a GitOps workflow (Week 8) the same way any other Kubernetes object does.

**Triton Inference Server** (NVIDIA) is the multi-framework, high-performance serving *runtime* itself — the actual process that loads models and runs inference, rather than a Kubernetes-level orchestration layer. Triton can load and serve models from TensorFlow, PyTorch, ONNX, and several other frameworks side-by-side in one running process, and it implements dynamic batching (Part 2) and multi-model serving (Part 1) natively as configuration, not custom code. Triton organizes what it serves around a **model repository** — a directory layout convention (one subdirectory per model, versioned subdirectories underneath, each with a `config.pbtxt` describing batching and instance settings) that Triton watches and loads from, which is what makes "add a new model" a file-system operation rather than a code change. Triton is frequently the thing running *inside* the Pods that KServe (or a hand-rolled Deployment) manages — the orchestration layer and the serving runtime are different concerns, solved by different pieces.

**Seldon Core** treats serving as a **graph**, not a single model behind a single endpoint. Its core abstraction, the `SeldonDeployment`, lets you compose a request pipeline out of multiple components — a model, a preprocessor, an **explainer** (which returns *why* a model produced a given prediction, not just the prediction itself), an **outlier/drift detector** (which flags when incoming data looks statistically unlike anything the model was trained on), and even A/B or multi-armed-bandit routing between models — as first-class, individually deployable graph nodes rather than bolted-on afterthoughts a team has to wire up by hand. This matters specifically for regulated or high-stakes ML use cases, where "the model returned a number" is not an acceptable answer on its own — you frequently also need "and here's why," and "and here's whether this input even looked like the training distribution," as part of the same served pipeline.

```
KServe:        Kubernetes-native orchestration -- InferenceService CRD,
                built on Knative, scale-to-zero, native traffic-splitting
                between model versions.

Triton:         The serving RUNTIME itself -- multi-framework, dynamic
                batching, model-repository layout -- frequently running
                INSIDE what KServe (or anything else) orchestrates.

Seldon Core:    Serving as an inference GRAPH -- explainers and outlier
                detectors are first-class graph nodes, not afterthoughts,
                built for pipelines that need more than "input -> output."
```

The practical takeaway: these aren't three competing ways to do the exact same thing — they answer different questions ("how do I orchestrate this on Kubernetes," "what actually runs the model efficiently," "how do I compose a whole inference pipeline, not just one model") and a real platform team's stack is much more likely to combine them (KServe orchestrating, Triton serving underneath) than to treat the choice as mutually exclusive.

---

## Part 4: Versioned Rollout — Canary and Shadow Traffic for a Model Version

Part 1 named the core problem: a new model version can look perfectly healthy by every standard Kubernetes signal (the process starts, the health check passes, requests return 200) and still be *worse* in a way none of that surfaces. The fix borrows the same mechanism Week 8 covers in depth for code deploys — canary rollout — but applies it to something a Deployment's rolling update has no concept of at all: routing a *controlled percentage* of real traffic to a new model version while the old version keeps serving the rest, and watching model-specific signals (not just HTTP status codes) before shifting more traffic over.

**Canary traffic splitting.** Instead of an all-at-once cutover, a small percentage of traffic (commonly starting around 5–10%) is routed to the new model version, with the rest continuing to hit the known-good current version. If the canary's metrics hold up over an evaluation window, the percentage is increased in steps (10% → 25% → 50% → 100%) rather than jumped straight to full traffic — the same progressive-delivery idea Week 8 covers for application code, applied here to a model artifact instead.

**Shadow traffic.** An even more conservative option: send a **copy** of live traffic to the new model version, but never return its response to the real caller — the old version's response is what the client actually sees, while the new version's output is logged and compared offline. Shadow traffic carries zero user-facing risk (a bad prediction from the shadowed model is never actually served) at the cost of not testing the new version under truly live response conditions the way a real canary does — it's a useful step *before* a canary, not a replacement for one.

Here's the traffic-split concept expressed the way a KServe `InferenceService` models it — a single object describing two model versions with a percentage split:

```yaml
apiVersion: serving.kserve.io/v1beta1
kind: InferenceService
metadata:
  name: recsys-ranker
spec:
  predictor:
    canaryTrafficPercent: 10
    model:
      modelFormat:
        name: sklearn
      storageUri: "s3://model-registry/recsys-ranker/v2"
  # The previous revision (v1) is retained automatically by KServe/Knative
  # and continues to receive the remaining 90% of traffic until the
  # canaryTrafficPercent is raised or the rollout is rolled back.
```

`canaryTrafficPercent: 10` is the whole mechanism in one field: 10% of requests hitting `recsys-ranker`'s stable endpoint get routed to the new (`v2`) revision described in this manifest, while the remaining 90% continue to hit the previous, already-proven revision — with no client anywhere needing to know two versions exist, exactly the same "one stable address in front of a changing backend" idea Session 5.2 built with label selectors, extended here to a weighted split instead of an all-or-nothing set of Endpoints.

**Rollback criteria — decided *before* the rollout starts, not improvised during it.** A canary rollout without concrete, pre-agreed rollback triggers is not actually a safety mechanism, just a rollout with extra steps. The criteria that matter for a model version, specifically:

- **Error rate and latency**, the same signals a code deploy would watch — a new model version that's dramatically slower (bigger, less optimized) or that's crashing on certain inputs shows up here first, and these are the easiest to automate.
- **Prediction distribution drift** — is the new version's output distribution statistically similar to the old version's, on the same live inputs, or has something shifted in a way that wasn't caught in offline evaluation?
- **A business or task-specific quality metric**, not just an infrastructure metric — click-through rate for a ranking model, false-positive rate for a fraud classifier — something that measures whether the model is actually doing its job better or worse, since "the server responded successfully" and "the model is right" are genuinely different claims.

If any rollback criterion is breached during the evaluation window, `canaryTrafficPercent` goes back to `0` (or the object is deleted/reverted) and 100% of traffic returns to the known-good version — a decision that should be automatable, not something a human has to remember to do under pressure at 2 a.m.

---

## Points to Remember

- **Serving a model is not "just a Deployment"** — model loading time and warm-up, dynamic batching, multi-model serving on shared GPUs, versioned rollout with model-specific evaluation, and protocol standardization are five concerns a typical stateless API doesn't have, and none of them is solved by Kubernetes primitives alone.
- **Dynamic batching trades a small, bounded added latency for a large GPU-throughput gain** — a batch dispatches the instant it hits `max_batch_size` OR the oldest waiting request hits `max_queue_delay`, whichever comes first; it helps most under bursty traffic and least (while still costing latency) under isolated, spaced-out requests.
- **KServe, Triton, and Seldon Core solve different layers of the same overall problem** — KServe is Kubernetes-native orchestration (the `InferenceService` CRD, built on Knative, with native traffic-splitting); Triton is the multi-framework serving runtime itself (model-repository layout, native dynamic batching); Seldon Core treats serving as a composable graph, with explainers and outlier detectors as first-class nodes. Real stacks frequently combine them rather than choosing exactly one.
- **A model-version rollout needs canary or shadow traffic, not just a rolling update** — a new version can pass every standard health check and still be a meaningfully worse model; `canaryTrafficPercent`-style splitting routes a controlled percentage of real traffic to the new version while the proven version keeps serving the rest.
- **Rollback criteria must be concrete and decided before the rollout starts** — error rate and latency, prediction-distribution drift, and a task-specific quality metric, not just "the server responded successfully."
- **The Core/Pro framing applies here too:** understanding why serving needs these five extra concerns and reasoning through a dynamic-batching trade-off is Core-path fluency; designing a full canary rollout plan for a model version — traffic-split progression, concrete rollback triggers, and the monitoring signals to back them — is the architect-level extension, and a direct forward-pointer to Week 8's progressive-delivery content for code deploys generally.

---

## Quick Check: Fill in the Blanks

1. A model server's readiness probe should check whether the model has actually finished loading and can run a real inference, not just whether something is __________ on the port.
2. __________ groups multiple concurrent inference requests together so a GPU processes them in one forward pass instead of many, trading a bounded amount of added latency for higher throughput.
3. A batch is dispatched the instant either it reaches `max_batch_size`, or the oldest waiting request has waited the full __________.
4. KServe's core API object, describing a served model declaratively including its traffic-split percentage, is the __________.
5. Sending a copy of live traffic to a new model version without ever returning its response to the real caller is called __________ traffic.

**Answers:** 1. listening — 2. Dynamic batching — 3. max queue delay (max wait window) — 4. InferenceService — 5. shadow

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-06/session-6.4-quiz.md`](../../assessments/quizzes/week-06/session-6.4-quiz.md) · Answer key: [`assessments/answer-keys/week-06/session-6.4-quiz-answers.md`](../../assessments/answer-keys/week-06/session-6.4-quiz-answers.md)

Interview-style questions for this topic are in the site's interactive interview-questions page for this session.

## Core path — guided activity

**Build a Request-Batching Simulator.** You'll be given a stream of inference requests with arrival timestamps, and your job is to implement the dynamic-batching algorithm from Part 2 — grouping requests into batches within a `max_batch_size` and `max_queue_delay` window — then compare throughput and latency across a no-batching baseline, a small-batch config, and a large-batch config, using real numbers instead of the diagram above. Full instructions: [`codebase/exercises/week-06/session-6.4/`](../../codebase/exercises/week-06/session-6.4/).

## Pro path — extended challenge

Design a full canary rollout plan for a new model version behind a KServe-style `InferenceService`: the traffic-split progression (starting percentage and step-up schedule), concrete numeric rollback criteria across error rate, latency, and prediction-distribution drift, and the monitoring signals that would actually back each criterion in a real system.

## What's next

Session 6.5 — **Multi-Tenancy on Shared GPU Clusters** — covers the other side of the "GPUs are expensive and scarce" problem this chapter touched on in Part 1: namespaces, quotas, and fair scheduling so multiple teams can share the same expensive hardware without stepping on each other.
