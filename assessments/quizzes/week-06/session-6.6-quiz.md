# Session 6.6 Quiz: Week 6 Lab — Mini Build Day

Six questions, mixed format, synthesizing the whole week. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** In this session's build, the `model-server-allow-gateway-only` NetworkPolicy's `podSelector` is `app: model-serverr` (one extra `r`), but both model-server Deployments' Pod templates carry the label `app: model-server`. What actually happens when this manifest set is applied to a real cluster with a NetworkPolicy-enforcing CNI?

A. `kubectl apply` rejects the NetworkPolicy outright with a validation error
B. The NetworkPolicy is created successfully and enforces nothing — every `model-server` Pod is left exactly as reachable as if no policy existed at all
C. The CNI automatically falls back to matching Pods by name instead
D. Both Deployments fail to create any Pods until the NetworkPolicy's selector is fixed

---

**2. (Short answer)** This build's namespace has a ResourceQuota capping `requests.nvidia.com/gpu` at `3`. `model-server-v1` runs 2 replicas requesting 1 GPU each; `model-server-v2` (the canary) runs 1 replica requesting 1 GPU. Explain why this specific arithmetic — 2 + 1 = 3 — matters, and what would actually happen at apply time if `model-server-v2` were changed to 2 replicas instead of 1.

---

**3. (Multiple choice)** Why does `model-server-v2` (the canary) sit on the `inference-canary-priority` PriorityClass, deliberately lower than `model-server-v1`'s `inference-high-priority`?

A. Lower-priority Pods get scheduled first, so the canary reaches Running state faster
B. PriorityClass only affects logging verbosity, not scheduling or preemption
C. Under GPU contention, the canary should be the one that waits or gets preempted first — never the stable, traffic-serving path
D. PriorityClass values must always increase with each new Deployment version

---

**4. (Scenario)** Someone applies this session's full manifest set to a real cluster. `kubectl apply -f .` reports every object created successfully. Using this session's "done well vs. done technically" framing, explain why that fact alone is not enough to conclude either the NetworkPolicy is actually protecting anything, or that both Deployments' combined GPU request actually fits the namespace's quota.

---

**5. (Short answer)** This build puts `model-server-v1` and `model-server-v2` behind a single Service (`model-server-svc`) with the same selector, `app: model-server`. Explain how this approximates a canary traffic split, what ratio it actually produces given the replica counts in this build, and name one thing a real, precisely-weighted canary rollout would need that a plain Kubernetes Service cannot provide.

---

**6. (Scenario)** A new engineer on your team asks why `validate_manifests.py` is useful at all for this build specifically, given that it can't apply anything to a real cluster. Using this session's own description of what the script checks, name the one check in this build that is fundamentally different in *scope* from anything Session 5.6's version of the script checked, and explain why that scope difference matters on a shared, multi-tenant cluster.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-06/session-6.6-quiz-answers.md`](../../answer-keys/week-06/session-6.6-quiz-answers.md)*
