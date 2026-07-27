# Session 6.4 Quiz: Model Serving Patterns

Six questions, mixed format. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** Why is a standard Kubernetes readiness probe ("is something listening on the port") actively wrong for a model-serving container?

A. Because model-serving containers never expose an HTTP port at all
B. Because the container can be listening on its port well before the model's weights have finished loading, so a request could hit a process that isn't actually ready to run a correct inference yet
C. Because Kubernetes readiness probes only work with `NodePort` Services, not `ClusterIP`
D. Because model-serving containers are always run as bare Pods, which don't support readiness probes

---

**2. (Short answer)** Explain, in your own words, why running one GPU per model — a strict one-to-one mapping — is often a poor use of expensive hardware, and name the serving-platform concept that directly addresses it.

---

**3. (Scenario)** A dynamic batcher is configured with `max_batch_size=8` and `max_queue_delay=15ms`. Six requests arrive within the first 4ms, and no further requests arrive for the next 200ms. Describe exactly what happens to this batch of six — when it dispatches, and why — and explain what would have happened differently if two more requests had arrived at the 6ms mark.

---

**4. (Multiple choice)** A platform team is deciding between KServe, Triton Inference Server, and Seldon Core. Which statement best describes the actual relationship between the three?

A. They are three mutually exclusive competitors solving the exact same problem, and a team must pick exactly one
B. Triton is deprecated in favor of KServe, and Seldon Core is deprecated in favor of both
C. They solve different layers of the serving problem — KServe is Kubernetes-native orchestration, Triton is a multi-framework serving runtime, and Seldon Core composes serving into a graph — and real stacks frequently combine them (e.g., Triton running as the runtime inside what KServe orchestrates)
D. KServe and Triton are identical products from different vendors, and Seldon Core only works outside Kubernetes

---

**5. (Short answer)** A new model version passes every standard Kubernetes health check — the container starts, the readiness probe passes, requests return HTTP 200 — but a canary rollout still flags it for rollback. Explain how this is possible, and name at least two model-specific signals (not HTTP-level signals) that a canary evaluation should be watching.

---

**6. (Scenario)** A team sets `canaryTrafficPercent: 10` on an `InferenceService` for a new model version and lets it run for an hour. Explain what fraction of real traffic is going to each version during that hour, what should happen next if the canary's metrics look healthy, and what should happen instead if a rollback criterion is breached — and why that decision should be automatable rather than something a human has to remember to do manually.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-06/session-6.4-quiz-answers.md`](../../answer-keys/week-06/session-6.4-quiz-answers.md)*
