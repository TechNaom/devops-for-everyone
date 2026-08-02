# Session 8.4 Quiz: ArgoCD / Flux in Practice

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-8.4-quiz-answers.md`](../../answer-keys/week-08/session-8.4-quiz-answers.md).

---

**Q1. (Multiple choice)** What does an ArgoCD Application's `spec.source` field actually declare?

A. Which Kubernetes cluster and namespace the manifests should be applied to
B. The Git repository, ref, and path holding the desired-state manifests
C. Whether sync should be manual or automated
D. The custom health check to run against the deployed resources

---

**Q2. (Short answer)** Explain the difference between `syncPolicy.automated.selfHeal` and `syncPolicy.automated.prune`, and describe one scenario where each one changes what actually happens to a running resource.

---

**Q3. (Fill in the blank)** Sync status answers whether live cluster state matches __________; health status answers whether what's deployed is __________.

---

**Q4. (Scenario)** During an outage, an on-call engineer runs `kubectl edit` to manually patch a Kubernetes Secret with a fresh credential on an Application that has `selfHeal: true`. A few minutes later the same alert fires again. Explain exactly what happened and what the engineer should have done instead.

---

**Q5. (Multiple choice)** Why does a model-serving Application typically need a custom health check instead of relying on ArgoCD's default Kubernetes health check?

A. Because ArgoCD cannot check the health of custom resources at all
B. Because the default check only verifies replica count and pod readiness, which can't distinguish "the model loaded and is responding correctly" from "the container is running but the model failed to load"
C. Because custom health checks are required for every Application regardless of workload type
D. Because Kubernetes doesn't support readiness probes for GPU workloads

---

**Q6. (Short answer)** Describe how a dev → staging → prod promotion pipeline for a model checkpoint is typically implemented under GitOps, and explain what makes "promoting" a model version auditable in a way a manual deployment action isn't.
