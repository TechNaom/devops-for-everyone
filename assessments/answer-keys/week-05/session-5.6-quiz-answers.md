# Session 5.6 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

Kubernetes label matching is an exact key/value match with no fuzzy, partial, or prefix behavior, and a Service's selector has no awareness of Deployments at all — it only ever selects Pods by their actual labels. `app: frontend-web` does not match any Pod labeled `app: frontend`, so the Service is created successfully, is assigned a ClusterIP, and simply has zero Endpoints. Nothing in `kubectl apply` or `kubectl get svc` output flags this; it only shows up in `kubectl get endpoints` or `kubectl describe svc`. A is wrong — Kubernetes does not validate that a Service's selector matches any existing Pods at creation time. C is wrong — there is no such fallback; Services never reference Deployments directly. D is wrong — the Deployment and its Pods are entirely unaffected by what any Service's selector says; only traffic routed *through* the Service is affected.

---

**2. Grading guidance**

A strong answer explains that CPU is a compressible resource — a container can briefly use more CPU than it requested (up to its limit, or even beyond momentarily with throttling as the consequence) because CPU time can be shared and throttled in fine-grained slices. A GPU is not compressible in that way: a container either has exclusive access to a whole GPU (or a whole GPU-fraction unit, depending on the device plugin) or it doesn't — there's no meaningful "borrow a bit more GPU than requested" the way there is for CPU. Kubernetes' extended-resource model reflects this directly: for resources like `nvidia.com/gpu`, request and limit are required to be equal, because allowing them to differ would imply a kind of overcommit or elasticity that doesn't actually exist for the hardware being requested.

Partial credit if the answer only says "GPUs can't be shared" without connecting that to why requests and limits specifically must be equal (as opposed to just "GPUs are scarce").

---

**3. Answer: C**

A container with no `resources` field at all gets QoS class `BestEffort` — the weakest of the three classes, and the first the kubelet evicts under node memory pressure. `Guaranteed` (A) requires every container's resources to have requests equal to limits, for every resource. `Burstable` (B) requires at least some requests to be set, even if they don't equal limits — which doesn't apply here since none are set. `Unscheduled` (D) isn't a real QoS class at all.

---

**4. Grading guidance**

A strong answer identifies that `kubectl apply` and `kubectl get deployments` only confirm that Kubernetes accepted the YAML as syntactically and structurally valid, and that the desired number of Pods currently exist and are running — neither one checks the *relationships* between objects that actually determine whether the app works. Specifically: `kubectl apply` succeeding says nothing about whether a Service's selector actually matches any Pod's labels (a Service can be created successfully with zero Endpoints and no error), and Pods being "Running" at the right replica count says nothing about their QoS class or whether they have any resource guarantees at all — a Pod can be fully `Running` with QoS class `BestEffort` and get evicted the moment the node comes under memory pressure. The strong answer should land on: "created successfully" and "running" are necessary conditions, but this session's whole point is that they are nowhere near sufficient ones, and the specific relationships between objects (selector-to-label-match, and resource guarantees) have to be checked separately, either by careful reading or by a tool like `validate_manifests.py`.

Full credit requires naming both specific gaps (the selector-match gap and the resources/QoS gap), not just asserting "you should check more things" in the abstract.

---

**5. Grading guidance**

This is a "depends," and a strong answer reasons about it rather than picking a side reflexively. Sharing a ConfigMap and Secret across multiple Deployments is good design when the values genuinely are the same thing for both consumers — as in this build, where both services legitimately need the same log level and the same inference API key, and there's no reason for those values to ever diverge between the two. It becomes a red flag the moment the two consumers' needs are likely to diverge — for instance, if `frontend` and `gpu-worker` might reasonably need different log levels, or if one of them should have a *different* credential than the other for least-privilege reasons (Session 5.3's RBAC point: giving both services read access to a shared Secret means both services' identities need blast-radius consideration if either is compromised). The general rule: shared configuration is fine when it's actually the same conceptual value; it becomes coupling you'll regret the moment the two services need to evolve independently, at which point splitting into per-service ConfigMaps/Secrets is the correct move even though it's more objects to manage.

Full credit requires reasoning about *when* sharing is appropriate rather than declaring it universally good or universally bad.

---

**6. Grading guidance**

`validate_manifests.py` is explicitly an offline, no-cluster-required check for a small, specific set of quiet, no-error mistakes: whether every Service's selector actually matches some Deployment's Pod template labels, whether every container has explicit resource requests and limits, and whether any GPU request agrees between `requests` and `limits`. Its value is that these are exactly the mistakes that produce zero errors and zero warnings from `kubectl apply` itself, so a mechanical, repeatable script catches them every time instead of depending on a human reviewer noticing a one-character label difference by eye.

What it can't catch — any answer naming one of these (or a comparable example) earns full credit: a typo in a container image name or tag (the YAML is syntactically fine; the image simply won't exist to pull); an RBAC rule that would reject the object outright when applied by a real service account with insufficient permissions; a missing CRD or API version that a specific cluster doesn't support; whether the referenced ConfigMap/Secret actually exists in the cluster at apply time (this script only checks consistency *within* the manifest set it's given, not against a live API server's actual state); or whether a node in the cluster actually has a GPU device plugin installed to satisfy an `nvidia.com/gpu` request at all. All of these require either a live API server (`kubectl apply --dry-run=server`) or an actually running cluster to catch.

Full credit requires both halves: correctly describing the script's actual scope (selector-matching and resource-completeness, offline) and naming at least one concrete category of mistake that requires a live cluster or API server to catch.
