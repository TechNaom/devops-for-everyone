# Session 6.5 Quiz: Multi-Tenancy on Shared GPU Clusters

Six questions, mixed format. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** A cluster has `research` and `inference-serving` Namespaces, each with no ResourceQuota configured, sharing one 8-GPU node pool. What actually stops the `research` Namespace from consuming all 8 GPUs, leaving none for `inference-serving`?

A. Nothing — a Namespace by itself enforces no resource limits, so this is fully possible without a ResourceQuota in place
B. Namespaces automatically split cluster resources evenly between however many Namespaces exist
C. The scheduler automatically caps each Namespace at half the cluster's total GPU count
D. Kubernetes RBAC automatically restricts each Namespace to a proportional share of the cluster

---

**2. (Short answer)** Explain the difference between what ResourceQuota and LimitRange each cap, and why a real shared cluster needs both together rather than either one alone.

---

**3. (Scenario)** A `research` Namespace has a ResourceQuota of `requests.nvidia.com/gpu: "4"` (currently at 3/4 used) and a LimitRange per-pod max of `nvidia.com/gpu: "2"`. A new Pod requesting 2 GPUs is submitted — well within the LimitRange per-pod ceiling on its own — but it's rejected. Minutes later, a different Pod requesting 3 GPUs in a single container is submitted to the same Namespace and is *also* rejected, but for a completely different reason. Explain both rejections precisely, including which specific check each one failed and in what order those checks run.

---

**4. (Short answer)** Two Pods, one with PriorityClass value 500,000 and one with value 500,000 (the same value), are both eligible to run on a fully-claimed GPU node. Can either one preempt the other to make room for itself? Explain the exact rule that applies here.

---

**5. (Scenario)** A cost-cutting intern in the low-priority `platform-experiments` Namespace copies a manifest that happens to reference the `inference-critical` PriorityClass (intended only for the `inference-serving` team's live traffic) onto their own exploratory batch job, and it gets admitted without error. Explain precisely what could go wrong as a result, and name the actual Kubernetes mechanism that should have been in place to prevent this from being submittable at all.

---

**6. (Scenario)** A platform team is designing quota for a 3-team, 8-GPU cluster and is deciding between two schemes: (a) three per-team ResourceQuota hard caps that sum to exactly 8, or (b) three per-team hard caps that sum to 12 (deliberately overlapping, relying on PriorityClass/preemption to resolve real contention). Explain the real trade-off between these two designs, and describe one condition under which scheme (b) is riskier than scheme (a) if it's set up carelessly.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-06/session-6.5-quiz-answers.md`](../../answer-keys/week-06/session-6.5-quiz-answers.md)*
