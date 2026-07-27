# Session 5.4 Quiz: Scheduling AI Workloads

Six questions, mixed format. Answer from memory first, then check against
[`session-5.4-quiz-answers.md`](../../answer-keys/week-05/session-5.4-quiz-answers.md).

---

**1. (Multiple choice)** A Pod's container sets `requests.memory: 512Mi` and `limits.memory: 1Gi`, and its actual usage climbs to 1.2Gi. What happens?

A. The kernel throttles the container's memory allocations until usage drops back under 1Gi
B. Nothing — `limits` is only advisory for memory, unlike CPU
C. The container is OOM-killed immediately, since it exceeded its memory limit
D. The Pod is evicted from the node and rescheduled elsewhere automatically

---

**2. (Short answer)** Explain, mechanically, why exceeding a CPU limit produces throttling instead of a kill, while exceeding a memory limit produces a kill instead of throttling. What is fundamentally different about CPU and memory as resources that causes this?

---

**3. (Scenario)** A team deploys a latency-sensitive inference service with no `resources` block at all on any container, reasoning "it's simpler, and we don't want to accidentally cap it." Weeks later, during a node memory-pressure event, this service is evicted before several much less important batch jobs on the same node, which stayed running. Explain exactly why, in terms of QoS class and eviction order.

---

**4. (Short answer)** A Pod's manifest requests `nvidia.com/gpu: 1` in both `requests` and `limits`. Why must those two values be equal for an extended resource like a GPU, when CPU commonly has `requests` set well below `limits`?

---

**5. (Scenario)** A cluster has 4 GPU nodes, each with exactly 1 GPU, and all 4 are currently running Pods that each requested `nvidia.com/gpu: 1`. A fifth Pod is submitted requesting `nvidia.com/gpu: 1`. Describe exactly what state this Pod ends up in, what `kubectl describe pod` would show in its Events section, and what the team's real options are to resolve it.

---

**6. (Scenario)** You're the architect reviewing a cluster where every GPU-requesting Pod, regardless of how much of the GPU its workload actually uses, claims an entire physical GPU exclusively. Explain why Kubernetes behaves this way by default, and describe at least one real approach (naming it honestly, without overclaiming specifics) that exists in the broader ecosystem to get finer-grained GPU sharing.

---

*Full answer key with model answers: [`assessments/answer-keys/week-05/session-5.4-quiz-answers.md`](../../answer-keys/week-05/session-5.4-quiz-answers.md)*
