# Session 5.6 Quiz: Week 5 Lab — Mini Build Day

Six questions, mixed format, synthesizing the whole week. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** In this session's build, `frontend-svc`'s selector is `app: frontend-web`, but the `frontend` Deployment's Pod template labels are `app: frontend`. What actually happens when this manifest set is applied to a real cluster?

A. `kubectl apply` rejects the Service outright with a validation error
B. The Service is created successfully, gets a ClusterIP, and has zero Endpoints — nothing errors
C. The Service automatically falls back to matching the Deployment by name instead
D. The Deployment fails to create any Pods until the labels are fixed

---

**2. (Short answer)** A container in this build's `gpu-worker` Deployment requests `nvidia.com/gpu: "1"` under both `resources.requests` and `resources.limits`, with identical values. Explain why Kubernetes requires these two values to agree for a GPU, when it doesn't require that for `cpu`.

---

**3. (Multiple choice)** A container is defined with no `resources` field at all. What QoS class does the kubelet assign its Pod by default?

A. Guaranteed
B. Burstable
C. BestEffort
D. Unscheduled

---

**4. (Scenario)** Someone applies this session's full manifest set to a real cluster. `kubectl apply -f .` reports every object created successfully, and `kubectl get deployments -n mini-build-day` shows both Deployments at their full desired replica count. Using this session's "done well vs. done technically" framing, explain why neither of those two facts is enough to conclude the build actually works.

---

**5. (Short answer)** This build's `app-config` ConfigMap and `app-secrets` Secret are each read by both the `frontend` and `gpu-worker` Deployments. Is sharing a single ConfigMap and Secret across two different Deployments good design, a red flag, or does it depend — justify your answer.

---

**6. (Scenario)** A new engineer on your team asks why `validate_manifests.py` is useful at all, if it can't actually apply anything to a cluster or catch every possible mistake. Using this session's own description of what the script can and can't check, explain what class of bugs it's specifically designed to catch, and name one real category of Kubernetes mistake it would NOT catch that only a live cluster (or `kubectl apply --dry-run=server`) would.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-05/session-5.6-quiz-answers.md`](../../answer-keys/week-05/session-5.6-quiz-answers.md)*
