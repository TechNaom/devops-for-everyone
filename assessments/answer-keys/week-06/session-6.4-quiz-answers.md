# Session 6.4 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

A typical container is considered "ready" the moment its process is up and listening — a fine default for a stateless API that has nothing else to initialize. A model-serving container has a real, often lengthy, initialization step (loading potentially tens of gigabytes of weights into RAM or onto a GPU) that has nothing to do with whether the port is open. If the port opens before that finishes, a request can arrive at a process that will hang, crash, or return output from a partially initialized model — which is why the readiness probe itself has to check "can I actually run a real inference right now," not just "is the socket open." A, C, and D are all false statements about Kubernetes or model-serving containers.

---

**2. Grading guidance — look for:**

- The core point: a single model frequently doesn't come close to saturating one GPU's compute or memory capacity, so a strict one-model-per-GPU mapping leaves expensive hardware sitting mostly idle most of the time — an economically wasteful default at GPU price points.
- The named concept: **multi-model serving** (loading and running several models within one serving process, sharing the same GPU, memory management, and process — the way Triton's model repository, for example, supports several models side by side).

Full credit requires both the reasoning (GPU underutilization by a single model) and the named concept (multi-model serving). Partial credit for identifying the waste without naming the mechanism that addresses it.

---

**3. Answer:**

The six requests are dispatched together as one batch **as soon as the sixth one arrives, at t=4ms** — not at the 15ms deadline. Even though the batch hasn't reached `max_batch_size=8`, nothing requires waiting for the deadline if there's a natural pause; in the algorithm from the chapter, a batch is dispatched immediately if a longer wait clearly won't add more requests before the deadline forces dispatch anyway — practically, with no further arrivals for 200ms, the batch would dispatch no later than the 15ms deadline (measured from whenever the wait window started for the oldest request in the batch) regardless. The precise dispatch time depends on the exact implementation, but the key reasoning point is: **it dispatches at or before the 15ms deadline, with whatever it has (six requests), because nothing else arrives to fill it to 8, and the oldest waiting request cannot be held past its `max_queue_delay`.**

If two more requests had arrived at the 6ms mark, that would bring the batch to eight — hitting `max_batch_size` — and the batch would dispatch **immediately at 6ms**, before the 15ms deadline, because reaching `max_batch_size` is a dispatch trigger on its own, independent of the wait-window clock.

Grading guidance: full credit requires (a) recognizing the batch dispatches at/before the 15ms deadline with 6 requests because nothing else arrives, and (b) recognizing that hitting `max_batch_size=8` at the 6ms mark would trigger immediate dispatch at 6ms rather than waiting for the deadline. Partial credit if only one of the two scenarios is reasoned through correctly.

---

**4. Answer: C**

KServe, Triton, and Seldon Core solve genuinely different layers of the same overall serving problem rather than competing head-to-head for the same job: KServe is the Kubernetes-native orchestration layer (the `InferenceService` CRD, built on Knative, handling scale-to-zero and traffic splitting); Triton is the actual multi-framework serving runtime that loads models and runs inference (organized around a model-repository directory layout, with native dynamic batching); Seldon Core treats serving as a composable inference graph, with explainers and outlier detectors as first-class nodes. It's common, not unusual, for a real production stack to combine them — e.g., Triton running as the serving runtime inside Pods that KServe orchestrates. A, B, and D all mischaracterize the relationship as competitive or deprecated when it's actually complementary/layered.

---

**5. Grading guidance — look for:**

- The core explanation: HTTP-level health signals (process up, port open, 200 status codes) only tell you the server is *running correctly*, not that the *model itself* is producing good predictions. A model can be syntactically and operationally perfect while being behaviorally worse — different predictions, a regression on a specific traffic slice, or an output-distribution drift — none of which shows up as an error or a non-200 response.
- At least two named model-specific signals, drawn from: **prediction-distribution drift** (is the new version's output distribution statistically similar to the old version's, on the same live inputs?), and a **task-specific business/quality metric** (e.g., click-through rate for a ranking model, false-positive rate for a fraud classifier) that measures whether the model is actually doing its job well, not just running without crashing.

Full credit requires the explanation of why HTTP-level health checks miss model-quality regressions, plus at least two correctly named model-specific signals (not "add more logging" or other HTTP/infra-only answers).

---

**6. Grading guidance**

- **During the hour:** 10% of real traffic is routed to the new model version, and the remaining 90% continues to hit the current, already-proven version — a controlled, bounded exposure rather than an all-or-nothing cutover.
- **If metrics look healthy:** the traffic percentage should be increased in steps (e.g., 10% → 25% → 50% → 100%) rather than jumped straight to full traffic, re-evaluating at each step — the same progressive-delivery idea Week 8 covers for code deploys, applied to a model version here.
- **If a rollback criterion is breached:** `canaryTrafficPercent` should be set back to 0 (or the rollout reverted), returning 100% of traffic to the known-good previous version immediately.
- **Why this should be automatable:** rollback decisions made manually, under pressure, in the middle of an incident are unreliable — a concrete, pre-agreed numeric threshold (on error rate, latency, or prediction drift) wired to an automatic rollback removes the dependency on someone noticing and acting correctly at 2 a.m., which is exactly the point of deciding rollback criteria *before* the rollout starts rather than improvising them during one.

Full credit requires the correct 10%/90% split, the step-up progression on success, the automatic-revert-to-0% on failure, and the reasoning for why automation matters here specifically.
