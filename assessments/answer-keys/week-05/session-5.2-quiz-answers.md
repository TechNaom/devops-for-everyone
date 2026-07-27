# Session 5.2 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

Kubernetes' scheduling unit is deliberately the group, not the individual container, because a large fraction of real workloads are already groups of tightly coupled processes that need to be co-located, share a network namespace, and share storage. Rather than build a separate grouping concept on top of "container," Kubernetes made the group itself (the Pod) the primitive — a single-container Pod is just the common case of a one-member group, not a special exception. A, C, and D describe real technical details somewhere in the container/Kubernetes stack, but none of them is the actual reason the Pod exists as the scheduling unit.

---

**2. Grading guidance — look for:**

- The chain: **Deployment manages a ReplicaSet, which manages Pods** — a strict three-level ownership relationship, not a Deployment managing Pods directly.
- **Declarative, controlled rollouts:** changing the image (or other Pod template fields) in a Deployment causes the controller to create a new ReplicaSet and incrementally shift traffic/replicas from the old ReplicaSet to the new one, rather than the engineer hand-managing two ReplicaSets.
- **Self-healing as a package:** because the Deployment owns a ReplicaSet, and the ReplicaSet's job is reconciling actual Pod count toward the desired count, a Deployment gets Session 5.1's control-loop guarantee automatically, without the engineer interacting with the ReplicaSet directly.

Full credit requires the correct chain (Deployment → ReplicaSet → Pods) plus both capabilities named. Partial credit if only the chain or only one capability is correctly described.

---

**3. Answer: No, this Service will have zero Endpoints.**

The Service's selector is `app: payments-api`. The Deployment's Pod template labels are `app: payments, tier: backend` — there is no label anywhere on the Pod matching `app: payments-api` (note the typo/mismatch: `payments-api` vs. `payments`). Kubernetes' selector matching requires an exact key/value match on every key listed in the selector; a near-miss like this does not partially match. `kubectl get endpoints payments-api-svc` (or `kubectl get endpointslices -l kubernetes.io/service-name=payments-api-svc`) would show the Service exists but lists `<none>` for its Endpoints — no error is raised anywhere, the Service is simply live with nothing behind it, and any connection to it will fail or hang rather than reaching a Pod.

Grading guidance: full credit requires identifying the exact label mismatch (not just "the labels don't match") and stating that the Service still exists/has an IP but has no Endpoints, with no error surfaced.

---

**4. Answer: A**

The Deployment's Pod template stamps the same labels (e.g., `app: hello-api`) onto every Pod it creates, regardless of how many replicas exist. Because the Service's selector was already correct and matches that label, all 8 Pods — the original 3 plus the 5 new ones — automatically qualify as Endpoints the moment they become Ready, with zero changes needed to the Service itself. B, C, and D all describe unnecessary manual work that the label-selector mechanism exists specifically to avoid.

---

**5. Grading guidance**

Correct answer: **`ClusterIP`** (also the default `type` if none is specified). It's the correct choice because it provides a stable virtual IP and DNS name reachable only from inside the cluster — exactly matching the stated requirement that nothing outside the cluster should connect directly. `NodePort` would additionally open a port on every node reachable from outside the cluster (more exposure than required, and mostly used as a stepping stone or debugging mechanism rather than a deliberate production choice), and `LoadBalancer` would go further still and provision a real external cloud load balancer, actively inviting outside traffic — the opposite of what's being asked for here.

Full credit requires naming `ClusterIP` and explaining the internal-only scope; partial credit if the answer is correct but doesn't explain why `NodePort`/`LoadBalancer` are wrong choices here.

---

**6. Grading guidance — expect, in order:**

1. **DNS resolution:** the frontend Pod's request to `http://cart-svc` is resolved by the cluster's internal DNS (CoreDNS) to the Service's stable ClusterIP.
2. **The Service's virtual IP:** that ClusterIP isn't attached to a real interface — the cluster networking layer (`kube-proxy`, via iptables/IPVS rules) intercepts connections to it.
3. **The label-selector match:** the Endpoints (or EndpointSlices) controller has already computed, continuously, the set of Pods whose labels match the Service's selector — that's the current candidate set to load-balance across.
4. **Final destination:** `kube-proxy`'s rules pick one Pod from that matching set and forward the connection to that Pod's real IP and target port, where the request executes inside a specific container.

For the second part: from the frontend Pod's point of view, **nothing changes**. The Endpoints controller notices the crashed Pod immediately and removes it from the matching set; the Deployment's ReplicaSet creates a replacement Pod (carrying the same label), which joins the matching set as soon as it's Ready. The frontend Pod only ever addressed the stable `cart-svc` name/IP and never held a reference to any individual Pod, so the churn underneath is fully absorbed by the Service — a request in flight to the crashed Pod may fail once, but subsequent requests transparently land on a healthy Pod with no configuration change anywhere.

Full credit requires all four steps in correct order plus the "nothing changes from the client's perspective" conclusion, tied explicitly to the label-selector mechanism absorbing the churn.
