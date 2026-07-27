# Session 6.6 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

NetworkPolicy label matching is an exact key/value match, with no fuzzy or partial behavior, and a NetworkPolicy's `podSelector` has no awareness of what it was "meant" to select — it only ever matches Pods whose actual labels agree exactly. `app: model-serverr` does not match any Pod labeled `app: model-server`, so the NetworkPolicy is created successfully but its `podSelector` matches zero real Pods, meaning it applies to nothing — every Pod that was supposed to be locked down to gateway-only ingress is left exactly as open as if no NetworkPolicy existed at all. Nothing in `kubectl apply` or `kubectl get networkpolicy` output flags this. A is wrong — Kubernetes does not validate that a NetworkPolicy's selector matches any existing Pods at creation time. C is wrong — there is no such fallback; selectors are exact label matches only. D is wrong — the Deployments and their Pods are entirely unaffected by what any NetworkPolicy's selector says; only network traffic is affected, and only if the CNI enforces NetworkPolicy at all.

---

**2. Grading guidance**

A strong answer explains that `inference-lab-quota`'s `hard.requests.nvidia.com/gpu: "3"` is an admission-time ceiling on the *sum* of every Pod's GPU request across the entire namespace, not a per-Deployment limit — so `model-server-v1`'s 2 replicas × 1 GPU (2 GPUs total) plus `model-server-v2`'s 1 replica × 1 GPU (1 GPU total) sums to exactly 3, matching the quota precisely with no headroom to spare. If `model-server-v2` were changed to 2 replicas, the namespace's total requested GPU would become 4, one over the quota's hard ceiling of 3. Each Deployment's YAML would still be individually valid and would each apply without error on its own — the rejection only happens at admission time, for whichever Deployment (or whichever new/updated ReplicaSet) happens to be evaluated once the total already exceeds the quota, which in practice usually means the last one applied gets a `exceeded quota` error while the earlier one(s) already succeeded. This is a namespace-wide, cross-object check, not something visible from reading either Deployment file alone.

Partial credit if the answer states the numbers add up correctly but doesn't explain that the failure is a namespace-wide admission-time rejection rather than a validation error on the specific file that "caused" it.

---

**3. Answer: C**

A cluster-scoped PriorityClass's `value` determines scheduling and preemption order: when GPU capacity on a node is scarce, the scheduler can evict (preempt) a lower-priority Pod to make room for a higher-priority one that would otherwise be unschedulable. Putting the canary on a lower-value PriorityClass than the stable version means that if GPU capacity gets tight, the canary is the Pod that waits or gets preempted first — protecting the traffic-serving path from ever being sacrificed for a small-blast-radius experiment. A is wrong — priority does not affect initial scheduling speed, only what happens under contention/preemption. B is wrong — PriorityClass has nothing to do with logging; it is purely a scheduling/preemption mechanism. D is wrong — there's no such rule; PriorityClass values are assigned deliberately based on which workloads should win under contention, not by a version-increment convention.

---

**4. Grading guidance**

A strong answer identifies that `kubectl apply` succeeding only confirms that Kubernetes accepted every object's YAML as syntactically and structurally valid and, for objects that don't depend on cluster capacity, that they were created — it says nothing about whether a NetworkPolicy's `podSelector` actually matches any real Pod's labels (it can be created successfully and select zero Pods, enforcing nothing, with no error), and nothing about whether the *sum* of GPU requests across every Deployment in the namespace fits the quota (each Deployment can individually apply cleanly while their combined total silently exceeds the ceiling, with the rejection only surfacing for whichever object happens to be evaluated last). The strong answer explicitly separates these two claims — "the objects were created" is necessary but nowhere near sufficient — and connects it back to this session's synthesis point: correctness on a shared cluster depends on relationships that span the whole manifest set (a selector against real labels, a sum against a quota), not on any single object being individually well-formed.

Full credit requires naming both specific gaps (the NetworkPolicy selector-match gap and the namespace-wide GPU-quota-sum gap), not just asserting "you should check more" in the abstract.

---

**5. Grading guidance**

A strong answer explains that a Kubernetes Service has no concept of "which Deployment" a Pod came from — only labels — so a single Service selecting `app: model-server` matches Pods from both `model-server-v1` and `model-server-v2` simultaneously, and `kube-proxy` then load-balances across every matching Endpoint roughly equally. With 2 v1 replicas and 1 v2 replica, that produces roughly a 2:1 split — about 67% of traffic to v1, about 33% to v2 — which is an artifact of the replica *count*, not a configured percentage. A real, precisely-weighted canary rollout (for instance, "route exactly 5% of traffic to v2") requires either a service mesh's traffic-split object (an Istio VirtualService's weight fields, a Linkerd or SMI TrafficSplit) or an ingress controller with canary-specific annotations (e.g., NGINX ingress's canary-weight annotation) — a plain Kubernetes Service has no notion of weighted routing at all, only equal-ish load-balancing across whatever Endpoints currently match its selector.

Full credit requires stating the mechanism (shared selector, no Deployment-awareness), naming the resulting approximate ratio tied to replica counts, and naming at least one concrete real-world mechanism (service mesh traffic-split or ingress canary annotation) that provides true weighted routing.

---

**6. Grading guidance**

Session 5.6's validator checked relationships entirely *within* a small, single-tenant manifest set: does each Service's selector match its own Deployment's Pod template, and does each container have resource requests/limits. This session's validator adds a check that is fundamentally different in scope: whether the *total* `nvidia.com/gpu` requested, summed across every Deployment's replicas in the entire namespace, fits within a single shared ResourceQuota object. That's not a check confined to one object or one Deployment-Service pair — it requires looking at every workload in the namespace together and summing across all of them before comparing to one external ceiling. That scope difference matters specifically on a shared, multi-tenant cluster because a ResourceQuota exists precisely to keep one tenant's namespace from consuming more than its fair share of a cluster other tenants also depend on — a mistake here isn't just "this one Service won't get traffic," it's "this namespace tried to take more shared capacity than a platform team allotted it," a class of bug that only exists once you're reasoning about multiple workloads sharing one bounded resource pool at once, not about any single workload in isolation.

Full credit requires identifying the GPU-quota-sum check specifically (not the NetworkPolicy check, which is scoped similarly to Session 5.6's selector checks) and explaining that its scope spans the whole namespace's workloads against one shared ceiling, rather than being confined to one object pair.
