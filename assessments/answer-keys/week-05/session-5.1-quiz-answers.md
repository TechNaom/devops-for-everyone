# Session 5.1 Quiz — Answer Key: Kubernetes' Actual Job

**Q1. Answer: B.**
Running a single container on a single machine is already solved (Week 4). Kubernetes exists for the coordination problem that appears the moment you have more than one machine: placement, failure detection, recovery, scaling, and rollouts across a fleet that fails unpredictably. A and D are Docker/Dockerfile-level concerns; C is unrelated to what Kubernetes actually adds.

**Q2. Model answer:**
An imperative instruction ("start 3 containers") is a one-time action — once it's executed, the system carries out that instruction and has no further relationship to it. If a container crashes an hour later, nothing about the original instruction causes any response, because the script that issued it already finished and exited; nobody is watching. A declarative instruction ("3 replicas should always be running") is a standing statement of intent that a controller is continuously responsible for keeping true — it isn't "done" after the first 3 containers start, it's an ongoing obligation. When a container crashes an hour later, the controller's next observation pass notices actual state (2) no longer matches desired state (3) and starts a replacement automatically, with no human or re-run script required. The key difference: imperative instructions describe an action; declarative ones describe a persistent goal something else keeps enforcing.

**Q3. Answer: observes, compares, acts** (order matters conceptually, exact wording can vary — accept synonyms like "checks"/"evaluates" for compares, "reconciles"/"takes action" for acts).

**Q4. Answer: C — the API server.**
The API server is the single front door to the cluster; every other component (scheduler, kubelet, controllers, `kubectl`) reads and writes cluster state only by going through the API server, which is the sole component permitted to talk directly to etcd. This centralizes validation, authorization, and consistency in one place instead of duplicating that logic everywhere.

**Q5. Model answer:**
1. The engineer's change (desired replica count 4 → 7) is sent through `kubectl`/the client to the **API server**, which validates it and writes the new desired state into **etcd**.
2. The Deployment's controller, watching the API server, notices on its next reconciliation pass that actual state (4 running Pods) no longer matches desired state (7) — a gap of 3.
3. The controller creates 3 new Pod objects (again, just writes through the API server into etcd) to close that gap.
4. The **scheduler** notices 3 new unscheduled Pods, evaluates available nodes against each Pod's resource requirements, and assigns each one to a suitable healthy node (writing that assignment back through the API server).
5. Each assigned node's **kubelet** notices a new Pod has been scheduled to its node, instructs the local container runtime to start it, and begins reporting that Pod's real status back to the API server.
6. Once all 3 new Pods are running and reporting healthy, actual state (7) matches desired state (7), and the controller goes quiet until the next discrepancy.
No component needed special-case logic for "an engineer manually asked for more replicas" — it's the identical reconciliation sequence as any other gap between desired and actual state.

**Q6. Model answer:**
All three are triggered by the exact same underlying mechanism — a controller noticing that desired state and actual state don't match, and taking action to close the gap. What differs between them is only *why* the gap appeared: self-healing is a gap caused by an unplanned failure (a Pod or node dying with the replica count unchanged); scaling is a gap caused by a deliberate change to *how many* replicas are desired; and a rolling update is a gap caused by a deliberate change to *what* the desired Pods should look like (a new container image), which additionally requires care about not letting the number of healthy Pods drop to zero mid-transition. The reconciliation logic itself — observe, compare, act — is identical in all three; only the source of the discrepancy changes.
