# Session 8.3 Quiz: GitOps Principles

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-8.3-quiz-answers.md`](../../answer-keys/week-08/session-8.3-quiz-answers.md).

---

**Q1. (Multiple choice)** What does a GitOps agent actually do, once it's running inside a cluster?

A. It waits for a CI pipeline to push a new deployment to it over an API
B. It continuously compares Git's declared state against the cluster's observed state and reconciles any difference automatically
C. It runs a one-time drift check whenever a human triggers it manually
D. It replaces the need for an evaluation gate before promoting a new model version

---

**Q2. (Short answer)** Explain push-based vs. pull-based deployment, and why the difference matters more for security than for anything about "declarative" configuration.

---

**Q3. (Fill in the blank)** In a pull-based GitOps setup, the agent runs __________ the cluster and holds only __________ credentials to the Git repository; the cluster's own write credentials never leave the cluster.

---

**Q4. (Multiple choice)** Which of the following is NOT one of the four OpenGitOps principles?

A. Declarative
B. Versioned and Immutable
C. Peer Reviewed by at least two engineers
D. Continuously Reconciled

---

**Q5. (Scenario)** A CI pipeline's deploy credential leaks. Under a push-based setup, this credential is a live kubeconfig with standing write access to production. Under a pull-based GitOps setup, the equivalent leaked credential is, at most, read/write access to a Git repository. Explain concretely what an attacker can and can't do in each scenario, and why the difference is the strongest practical argument for GitOps.

---

**Q6. (Short answer)** Explain why "what model version was actually serving production at a specific moment" is a much easier question to answer under GitOps than under a push-based deployment pipeline, and why that matters more for AI systems than for a typical stateless web service.
