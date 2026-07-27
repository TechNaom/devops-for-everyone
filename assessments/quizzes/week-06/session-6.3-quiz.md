# Session 6.3 Quiz: Autoscaling

Six questions, mixed format. Answer from memory first, then check against
[`session-6.3-quiz-answers.md`](../../answer-keys/week-06/session-6.3-quiz-answers.md).

---

**1. (Multiple choice)** A Deployment has 5 replicas, each averaging 90% CPU utilization, and its HPA has `averageUtilization: target: 60`. What replica count does HPA compute?

A. `ceil(5 × (60/90))` = 4
B. `ceil(5 × (90/60))` = 8
C. 10, because HPA always doubles under sustained overload
D. HPA cannot scale on CPU utilization directly, only on absolute millicore values

---

**2. (Short answer)** Explain why VPA's `Auto` update mode requires evicting and recreating a running Pod, rather than resizing it in place — and why this makes `updateMode: "Off"` or `"Initial"` a legitimate, deliberate production choice rather than a half-measure.

---

**3. (Scenario)** A team configures both HPA and VPA on the same Deployment, both watching CPU utilization — HPA to add replicas, VPA to grow each Pod's CPU request. Within a day, they notice the Deployment's Pods are restarting far more often than expected, and replica count seems to oscillate. Explain, mechanically, why this happens.

---

**4. (Short answer)** Explain why the Cluster Autoscaler's trigger condition is a `Pending` Pod rather than a node utilization percentage, and why GPU node scale-up under this mechanism takes meaningfully longer than CPU node scale-up.

---

**5. (Scenario)** An inference Deployment's HPA is configured on CPU utilization at a 60% target. During a real traffic spike, GPU utilization on every replica hits 100% and queue depth grows sharply, but CPU utilization barely moves, and HPA never fires. Explain exactly why this happens, and what metric(s) would have avoided it.

---

**6. (Scenario)** You're the architect deciding whether a customer-facing, latency-SLA-bound inference service needs a warm pool of pre-loaded GPU replicas above its steady-state need, versus relying on reactive autoscaling alone. Walk through the trade-off you'd actually weigh, and name at least one workload characteristic that would push the decision toward each option.

---

*Full answer key with model answers: [`assessments/answer-keys/week-06/session-6.3-quiz-answers.md`](../../answer-keys/week-06/session-6.3-quiz-answers.md)*
