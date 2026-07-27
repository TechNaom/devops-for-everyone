# Session 6.3 Quiz Answers: Autoscaling

---

**1. Answer: B.**
HPA's formula is `desiredReplicas = ceil(currentReplicas × (currentMetricValue /
targetMetricValue))`. Plugging in: `ceil(5 × (90/60)) = ceil(7.5) = 8`. Answer A
inverts the ratio (that would be the formula for computing what target would
already be satisfied, not the scale decision). HPA doesn't "always double"
(answer C) — the formula scales proportionally to how far over target the
metric actually is. And HPA absolutely can and commonly does scale on a
percentage-based `Utilization` metric type (answer D is simply false) — that's
its most common built-in metric.

---

**2. Model answer.**
Kubernetes has no built-in mechanism for VPA to change a running container's
cgroup resource limits in place — there is no live in-place resize primitive
triggered by VPA as of the version this program is written against. So to
apply a new recommendation in `Auto` mode, VPA has to evict the existing Pod
and let it be recreated with the updated `resources` block, which means a
real restart: the Pod briefly leaves the Service's endpoint pool, loses any
in-memory state or warmed cache, and — for a model-serving Pod specifically —
pays a real cold-start cost reloading the model. Because every VPA-driven
resize is a disruption, not a free background adjustment, choosing
`updateMode: "Off"` (recommendation-only, a human applies changes
deliberately) or `"Initial"` (apply only at Pod creation, never touch a
running Pod) is a legitimate, deliberate choice for any workload where
restarts are expensive — not a half-measure or a sign of under-configuring
VPA.

---

**3. Model answer.**
HPA and VPA are two separate control loops both reacting to the same CPU
metric, and each one's corrective action changes the very signal the other is
watching. Rising CPU utilization triggers HPA to add more replicas — spreading
the same total load across more Pods, which lowers the average per-Pod CPU
utilization VPA is watching. At roughly the same time, VPA sees that same
rising CPU signal and concludes each Pod needs a larger CPU request, and
(in `Auto` mode) evicts and recreates Pods with bigger requests — resizing and
restarting the very Pods HPA is trying to count and scale. The two loops end
up correcting the same signal through two different, interfering mechanisms:
HPA's added replicas suppress the signal VPA is reacting to, and VPA's
restarts disrupt the replica count HPA is trying to manage — producing
exactly the restart churn and replica-count oscillation the team is seeing.
The fix is pointing the two autoscalers at different metrics (or different
resources) for the same workload, never the same one.

---

**4. Model answer.**
The Cluster Autoscaler's trigger is structural, not a utilization threshold:
it watches for Pods sitting `Pending` because no existing node has enough
unclaimed capacity to schedule them, and only then provisions a new node.
A cluster can have plenty of idle CPU/memory headroom and still correctly
trigger a scale-up if a Pod is `Pending` for a resource nothing has free —
exactly the GPU-scarcity scenario Session 5.4 covered. GPU node scale-up
takes meaningfully longer than CPU node scale-up because provisioning a
GPU-attached instance (often a scarcer, quota-constrained instance type),
booting it, and completing GPU driver and device-plugin initialization
before the node can advertise `nvidia.com/gpu` as schedulable capacity is a
heavier operation than booting a plain CPU VM — routinely several minutes
end to end, versus roughly a minute or two for a CPU-only node, and
sometimes longer still if the GPU SKU itself has limited regional
availability.

---

**5. Model answer.**
CPU utilization on a GPU-bound inference replica is a poor proxy for how
loaded that replica actually is — the real bottleneck resource is the GPU,
and it's common for CPU usage to stay flat and unremarkable even while the
GPU is fully saturated and a backlog of unserved requests is building. Since
HPA is only watching CPU against a 60% target, and CPU never crosses that
threshold, HPA never computes a higher desired replica count and never
fires — regardless of how badly the service is actually falling behind for
real users. The metrics that would have caught this are ones that actually
track inference load: GPU utilization pulled through a metrics exporter,
queue depth (how many requests are waiting), or requests-in-flight (how many
are actively being processed against a known per-replica capacity) — any of
these, plumbed into HPA through the custom or external metrics API, would
have crossed a meaningful threshold and triggered scaling well before users
noticed degraded latency.

---

**6. Model answer.**
There's no mechanism-level fix for GPU node boot time or model-load cold
start — a warm pool trades continuous, real money (GPU replicas kept running
and model-loaded above steady-state need, sitting partially idle much of the
time) against protection from a scale-up lag that can otherwise run into
many minutes end to end. The trade-off to weigh honestly: the cost of the
idle warm capacity versus the cost of a real, user-visible latency or
error-rate event during an unpredicted spike. Characteristics pushing toward
a warm pool: a hard latency SLA, customer-facing traffic, spiky or
hard-to-predict demand patterns, and a business cost to a bad user experience
during a spike that clearly outweighs the idle-GPU spend. Characteristics
pushing toward reactive scaling alone (no warm pool): asynchronous or batch
inference work where a multi-minute queue delay is tolerable, cost-sensitive
workloads without a hard SLA, or traffic patterns predictable enough that
scheduled/predictive pre-warming (not a permanent warm pool) can cover the
known peaks instead.
