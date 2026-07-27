# Session 6.1 Quiz: Cluster Networking & the CNI

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-6.1-quiz-answers.md`](../../answer-keys/week-06/session-6.1-quiz-answers.md).

---

**Q1. (Multiple choice)** What does Kubernetes' networking model guarantee about Pod-to-Pod traffic?

A. Pods on the same node can reach each other directly; Pods on different nodes need a Service
B. Every Pod gets its own IP and can reach every other Pod directly, cluster-wide, with no NAT
C. Pods must always go through an Ingress controller to reach one another
D. Only Pods in the same namespace can reach each other by default

---

**Q2. (Short answer)** Explain the difference between the CNI *specification* and a CNI *plugin*. Why does Kubernetes delegate Pod networking to a plugin instead of implementing it directly?

---

**Q3. (Fill in the blank)** When a Pod is created, the installed CNI plugin does three things: it __________ an IP address to the Pod, it __________ routes so that IP is reachable cluster-wide without NAT, and it __________ any NetworkPolicy that selects that Pod, if the plugin supports it.

---

**Q4. (Multiple choice)** A cluster is running a CNI plugin that does not support NetworkPolicy enforcement. An engineer applies a correctly-written NetworkPolicy object. What actually happens?

A. `kubectl apply` rejects the object outright
B. The object is validated and stored, but no traffic is actually restricted
C. Kubernetes automatically falls back to a different, policy-capable CNI
D. All traffic in the cluster is blocked until a compatible CNI is installed

---

**Q5. (Scenario)** A `model-server` Pod in the `ml-serving` namespace suddenly can't be reached by an `api-gateway` Pod in the `platform` namespace, even though both Pods are healthy and running. A `deny-all-ingress` NetworkPolicy was applied to `ml-serving` yesterday. Explain, step by step, what's actually happening and what the correct fix looks like — and why simply deleting the deny-all policy would be the wrong fix.

---

**Q6. (Short answer)** Explain the difference between "default-allow" and "default-deny" in Kubernetes NetworkPolicy, and why a rule allowing traffic from Pods labeled `app: api-gateway` — with no `namespaceSelector` — can be a real security gap in a multi-tenant cluster.
