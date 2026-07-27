# Session 5.2 Quiz: Pods, Deployments & Services

Six questions, mixed format. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** Why does Kubernetes schedule Pods instead of scheduling bare containers directly?

A. Containers cannot run on Kubernetes nodes without a wrapper object for licensing reasons
B. A Pod is the group-scheduling unit — one or more containers that need to be co-located, share a network namespace, and share storage are the general case, and a single container is simply the common case of a group with one member
C. Pods are required so that Kubernetes can assign a PID namespace separate from the container runtime
D. Bare containers cannot have labels, so they cannot be tracked by the control plane

---

**2. (Short answer)** Explain the full management chain from Deployment down to a running Pod, and name the two concrete capabilities a Deployment adds on top of what a bare ReplicaSet already gives you.

---

**3. (Scenario)** A Service manifest has `spec.selector: { app: payments-api }`. A Deployment's Pod template has `metadata.labels: { app: payments, tier: backend }`. Will this Service have any Endpoints? Explain exactly why or why not, and describe what a `kubectl get endpoints` (or `kubectl get endpointslices`) check would show.

---

**4. (Multiple choice)** A team scales a Deployment from 3 replicas to 8. What has to happen for the Deployment's existing Service to correctly load-balance across all 8 Pods, assuming the Service's selector was already correct?

A. Nothing — the new Pods are stamped with the same labels as the existing Pods by the Deployment's Pod template, so they automatically become matching Endpoints with no changes to the Service
B. The Service's `spec.selector` must be manually updated to reflect the new replica count
C. The Service must be deleted and recreated so it picks up the new Pod count
D. A new Service must be created specifically for the 5 new Pods

---

**5. (Short answer)** You need to expose an internal `orders-api` Service so that only other Pods inside the same cluster can reach it — nothing outside the cluster should ever connect to it directly. Which Service `type` do you use, and why is it the correct default choice rather than `NodePort` or `LoadBalancer`?

---

**6. (Scenario)** Trace a request from a frontend Pod to `http://cart-svc` all the way to a specific backend Pod, naming each of the following in the correct order: DNS resolution, the Service's virtual IP, the label-selector match, and the final destination. Then explain what happens to this path, from the frontend Pod's point of view, if the backend Pod currently handling requests crashes mid-rollout.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-05/session-5.2-quiz-answers.md`](../../answer-keys/week-05/session-5.2-quiz-answers.md)*
