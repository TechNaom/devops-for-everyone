# Session 5.5 Quiz: Debugging a Broken Deployment

Six questions, mixed format. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** `kubectl get pods` shows a Pod with `STATUS` of `CrashLoopBackOff`. What does that status actually tell you about the container?

A. The container image could never be pulled from the registry
B. The scheduler could not find a node with enough free resources to place the Pod
C. The container started successfully at least once, then exited, repeatedly enough that the kubelet is now waiting between restart attempts
D. The container is healthy and simply hasn't received traffic yet

---

**2. (Short answer)** Explain the difference between what `kubectl logs <pod>` shows you and what `kubectl logs <pod> --previous` shows you, and describe a specific situation where using the plain (non-`--previous`) command would mislead you into thinking there's nothing useful in the logs.

---

**3. (Multiple choice)** A Pod is stuck in `Pending`, and `kubectl describe pod` shows a `FailedScheduling` event reading `0/8 nodes are available: 8 Insufficient memory`. What is the most direct, correct next step?

A. Run `kubectl logs --previous` on the Pod to see its application logs
B. Check the Pod's `resources.requests.memory` against what's actually allocatable on the cluster's nodes, and either reduce the request or add capacity
C. Restart the Deployment with `kubectl rollout restart`
D. Check the ConfigMap the Pod's container references for a missing key

---

**4. (Scenario)** Three replicas of a Deployment all show `ImagePullBackOff`. `kubectl describe pod` on one of them shows the event message `Failed to pull image "ghcr.io/example/billing-svc:1.4.2": pull access denied, repository does not exist or may require authorization`. Walk through what this message tells you versus what it rules out, and name the two most likely concrete causes.

---

**5. (Short answer)** Describe the correct order to run the three core diagnostic commands (`get pods`, `describe pod`, `logs`) when investigating a broken Deployment, and explain specifically why running `logs` first, before confirming the Pod's status, can waste time on certain kinds of failures.

---

**6. (Scenario)** A Pod is in `CrashLoopBackOff`. `kubectl describe pod` confirms the container started and exited with `Exit Code: 1` every time. `kubectl logs` (no flag) on the current instance shows no output at all. Explain exactly why the current-instance logs might be empty here, what command you'd run next, and why a `CreateContainerConfigError` status would have told a meaningfully different story than what you're seeing.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-05/session-5.5-quiz-answers.md`](../../answer-keys/week-05/session-5.5-quiz-answers.md)*
