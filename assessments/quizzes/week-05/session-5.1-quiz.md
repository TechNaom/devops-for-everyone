# Session 5.1 Quiz: Kubernetes' Actual Job

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-5.1-quiz-answers.md`](../../answer-keys/week-05/session-5.1-quiz-answers.md).

---

**Q1. (Multiple choice)** Which best describes the actual problem Kubernetes solves, beyond what Docker (Week 4) already solves?

A. How to build a smaller container image
B. How to coordinate containers reliably across many machines that fail on their own schedule
C. How to write a Dockerfile that installs fewer dependencies
D. How to give a single container more CPU

---

**Q2. (Short answer)** In your own words, explain the difference between an *imperative* instruction ("start 3 containers") and a *declarative* one ("3 replicas should always be running"). Why does that difference matter when a container crashes an hour after the instruction was given?

---

**Q3. (Fill in the blank)** A controller's reconciliation loop repeats three steps forever: it __________ the actual state of the world, __________ it against the declared desired state, and __________ to close any gap it finds.

---

**Q4. (Multiple choice)** Which control-plane component is the *only* one that reads from and writes to etcd directly?

A. The kubelet
B. The scheduler
C. The API server
D. The container runtime

---

**Q5. (Scenario)** A Deployment declares 4 replicas of a service. Right now, 4 are healthy and running. An engineer changes the declared replica count to 7. No Pods have crashed. Explain, step by step, what happens next inside the control plane, and name which component does each step.

---

**Q6. (Short answer)** Explain why self-healing, scaling, and rolling updates are described in this chapter as "the same mechanism" rather than three separate Kubernetes features. What's the one thing that actually differs between the three cases?
