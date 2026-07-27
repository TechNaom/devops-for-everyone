# Session 6.3: Autoscaling

**Week:** 6 — Kubernetes at Production Scale
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 5.4 taught you how the scheduler decides whether a *single* Pod fits on a node right now, given its requests, limits, and any GPU it's asking for. That's a static, one-shot question. This chapter is about the mechanism that keeps asking that question over time and reacts to the answer changing: **autoscaling** — deciding, continuously, whether you have the right number of replicas, the right size of Pod, and the right number of nodes for the load you're actually carrying right now, not the load you provisioned for on day one.

Kubernetes ships three distinct autoscalers, and conflating them is the single most common autoscaling mistake: the **Horizontal Pod Autoscaler (HPA)** changes *how many* replicas of a Deployment exist, the **Vertical Pod Autoscaler (VPA)** changes *how big* a single Pod's own requests/limits are, and the **Cluster Autoscaler** changes *how many nodes* the cluster itself has. Each solves a genuinely different problem, each has a genuinely different failure mode, and — this is the part that turns "I know what HPA is" into "I can be trusted to run autoscaling on a production model-serving cluster" — none of them were designed with a GPU-backed inference workload in mind. A stateless CPU web API scaling from 3 replicas to 9 in response to a traffic spike is a solved problem your cluster handles in seconds. The exact same spike hitting a GPU-backed model-serving Deployment can mean minutes of users hitting a slow or overloaded service while a brand-new GPU node boots, a driver initializes, and a multi-gigabyte model loads into memory — and the standard autoscaling playbook, unmodified, will make bad decisions against that reality unless you understand exactly where it breaks.

---

## Part 1: The Horizontal Pod Autoscaler (HPA) — Scaling Replica Count

### What HPA actually does, mechanically

The HPA is a control loop, running inside the cluster, that periodically (every 15 seconds by default) checks one or more metrics for a target Deployment (or ReplicaSet/StatefulSet) and adjusts its **replica count** to try to bring that metric back to a target value. It does not touch a Pod's own `resources` block at all — it only ever changes *how many copies* of the existing Pod template are running.

The core formula HPA uses, for a single metric, is deliberately simple:

```
desiredReplicas = ceil(currentReplicas × (currentMetricValue / targetMetricValue))
```

A Deployment running 4 replicas, each averaging 80% CPU utilization against a target of 50%, gets `ceil(4 × (80/50)) = ceil(6.4) = 7` replicas. The same Deployment sitting at 20% CPU against the same 50% target gets `ceil(4 × (20/50)) = ceil(1.6) = 2` replicas (subject to a configured `minReplicas` floor). This is the entire mechanism at its core — everything else in HPA (metrics sources, stabilization windows, multiple metrics) is refinement around this one calculation.

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: web-api-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: web-api
  minReplicas: 2
  maxReplicas: 10
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: 50
```

### CPU/memory metrics, and why custom metrics exist at all

HPA's default, built-in metric sources are CPU and memory utilization, sourced from the **Kubernetes Metrics Server** (a cluster add-on that samples `kubelet` resource usage). This works fine for a genuinely CPU-bound workload — a web API doing request parsing and business logic where CPU usage tracks request load reasonably well. It works badly, or not at all, for workloads where CPU utilization isn't the thing that actually predicts whether the service is falling behind: a queue-worker whose CPU sits low while a backlog of unprocessed messages grows, or — the case this chapter cares about most — an inference server whose GPU is the actual bottleneck resource while CPU utilization stays unremarkable.

This is what the **custom metrics API** and **external metrics API** exist to solve: HPA can scale on *any* metric your monitoring stack exposes through those APIs — queue depth, requests-in-flight, GPU utilization, p95 latency, anything — not just CPU/memory. The formula doesn't change; only the metric being plugged into it does. Getting this pipeline wired up (a metrics adapter exposing your chosen metric through the custom/external metrics API) is real, non-trivial infrastructure work, but it's the difference between an HPA that reacts to the thing that actually predicts load, and one that reacts to a proxy that happens to be convenient because it's built in.

<!-- what-is: why the tolerance band and stabilization window exist -->
**What is... the tolerance band and stabilization window, and why HPA doesn't scale on every single sample?** Two dampening mechanisms keep HPA from thrashing (constantly scaling up and down in response to normal noise). First, a **tolerance band** (10% by default): HPA only acts if the computed desired replica count differs from the current count by more than that tolerance — a metric bouncing between 48% and 52% against a 50% target produces no scaling event at all, because it's within the noise band. Second, a **stabilization window**, applied specifically to scale-*down* decisions (5 minutes by default): HPA looks back over that window and picks the highest recommended replica count seen in it, rather than immediately shrinking the moment load dips. This exists because scaling down too eagerly, only to immediately need to scale back up when load returns a minute later, is worse than briefly running a couple of extra replicas — the asymmetry is deliberate: scale up fast, scale down cautiously.

### Core takeaway

HPA changes replica count based on a metric-versus-target ratio, checked periodically, with dampening logic that scales up quickly and down cautiously. It has no concept of GPUs, model-loading time, or request queues unless you explicitly wire a custom metric in — by default, it only sees CPU and memory, which is very often the wrong signal for an inference workload, a problem Part 4 comes back to directly.

---

## Part 2: The Vertical Pod Autoscaler (VPA) — Resizing a Pod's Own Requests/Limits

### What VPA actually does, and why it's a fundamentally different lever

Where HPA changes *how many* Pods exist, the **Vertical Pod Autoscaler** changes *how big* each individual Pod's own `resources.requests` (and optionally `limits`) are — the exact numbers Session 5.4 taught you the scheduler uses to place a Pod and the kubelet uses to enforce it. VPA watches a workload's actual historical resource usage and recommends (or, depending on its `updateMode`, automatically applies) revised requests/limits values that better match real consumption, rather than whatever number a developer guessed when they first wrote the manifest.

This solves a real, common problem: a team writes `requests.memory: 4Gi` for a service on day one, out of caution or guesswork, and the service actually uses 800Mi in steady state — a wasteful over-request that eats cluster capacity other Pods could have used, and directly costs money on GPU-adjacent nodes where capacity is expensive. VPA, run in recommendation-only mode at minimum, surfaces exactly this kind of mis-sizing with real usage data instead of a guess.

```yaml
apiVersion: autoscaling.k8s.io/v1
kind: VerticalPodAutoscaler
metadata:
  name: web-api-vpa
spec:
  targetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: web-api
  updatePolicy:
    updateMode: "Auto"
  resourcePolicy:
    containerPolicies:
      - containerName: "*"
        minAllowed:
          cpu: "100m"
          memory: "128Mi"
        maxAllowed:
          cpu: "2"
          memory: "4Gi"
```

### The sharp edge: VPA cannot resize a running Pod in place

This is the single most important operational fact about VPA, and the one most likely to surprise someone using it for the first time: **VPA cannot change a running container's resource allocation while it keeps running.** Kubernetes (as of the version this program is written against) has no live in-place resize primitive for a container's cgroup limits triggered by VPA — to apply a new recommendation in `Auto` mode, VPA has to **evict and recreate the Pod** with the new `resources` block. That means every VPA-driven resize is a disruption: the Pod restarts, briefly leaves the Service's endpoint pool, and (for anything holding in-memory state, warmed caches, or — directly relevant to this program — a loaded model) pays a real cold-start cost on the way back up. This is exactly why `updateMode: "Off"` (recommendation-only, a human applies changes deliberately) or `"Initial"` (apply only at Pod creation, never touch a running Pod) are common, deliberate choices in production, not a failure to configure VPA correctly — for a workload where restarts are expensive, "advise me, don't act automatically" is often the right call, not a compromise.

### Why HPA and VPA fight each other on the same metric

The single most important interaction to understand, and a frequent real-world misconfiguration: **do not point HPA and VPA at the same resource metric (typically CPU) for the same workload simultaneously.** Here's exactly why they conflict. Say CPU utilization climbs. HPA's response to rising CPU utilization is to add more replicas, spreading the same total load across more Pods so each one's utilization comes back down. VPA's response to the same signal — if it's also watching CPU on the same workload — is to conclude each Pod needs a *bigger* CPU request/limit, and resize the Pods themselves. Run both against the same metric at once and you get two control loops correcting the same signal through two different mechanisms, each one's action changing the input the other is reacting to: HPA's added replicas change the average utilization per Pod that VPA is watching, and VPA's resource resizes change the very Pods HPA is trying to count and evict/recreate. In practice this produces flapping, restart storms, or a genuinely undefined steady state rather than a clean convergence to the right answer.

<!-- what-is: the safe way to combine HPA and VPA -->
**What is... the safe way to actually use both together?** Point them at *different* metrics, or restrict VPA to a resource HPA isn't scaling on. A common, safe pattern: HPA scales replica count on a custom metric like queue depth or requests-in-flight, while VPA (often in recommendation-only mode) right-sizes memory — a resource HPA in this setup isn't touching at all. Another safe, common pattern: use VPA in `"Off"` mode purely for its recommendations, review them periodically as a human, and let HPA own the only automated scaling decision. What's never safe is both autoscalers automatically acting on the *same* metric for the *same* workload at the *same* time.

### Core takeaway

VPA resizes a Pod's own requests/limits based on observed real usage, but doing so in `Auto` mode requires evicting and recreating the Pod — a real disruption, not a free lunch — and it must never be pointed at the same metric HPA is scaling on for the same workload, or the two control loops will fight each other.

---

## Part 3: The Cluster Autoscaler — Adding and Removing Nodes

### What triggers it: unschedulable Pods, not utilization

The **Cluster Autoscaler** operates one layer below HPA and VPA: it doesn't watch CPU or memory utilization percentages at all. Its trigger is structural and binary — it watches for Pods sitting in the **`Pending`** state because no existing node in the cluster has enough unclaimed capacity to schedule them (exactly the `Pending`-Pod diagnostic Session 5.4 walked through), and, when it finds one, it provisions a new node from the cloud provider's node pool/autoscaling group and adds it to the cluster. On the way down, it identifies nodes that are significantly underutilized *and* whose Pods could all be safely rescheduled elsewhere, cordons and drains them, and removes them from the cluster to stop paying for idle capacity.

This is a genuinely different question from "is this node busy" — a Cluster Autoscaler doesn't scale up because a node's CPU is at 95%; it scales up because a **Pod couldn't be placed anywhere at all**. A cluster with plenty of idle CPU headroom but zero free GPUs, with a GPU-requesting Pod stuck `Pending`, is exactly the trigger condition the Cluster Autoscaler is built to react to — it's the automated version of the "add a GPU node" resolution Session 5.4's worked scenario described a human doing manually.

### The GPU-specific sharp edge: node provisioning time is not a rounding error

Here is where cluster autoscaling and AI infrastructure genuinely diverge from the generic case. Adding a new **CPU-only** node to most cloud-managed clusters is fast — the underlying VM boots, joins the cluster, and becomes schedulable in something on the order of a minute or two. Adding a new **GPU** node is a meaningfully slower, heavier operation: provisioning GPU-attached compute (often a scarcer instance type with its own quota and availability constraints), booting it, and — critically — completing GPU driver and device-plugin initialization before the node can actually advertise `nvidia.com/gpu` as schedulable capacity, routinely takes **several minutes**, and in capacity-constrained regions or for less common GPU SKUs, the underlying instance may not even be immediately available at all. A Pod that triggers a GPU-node scale-up event is not getting help in seconds; it's waiting through a real, multi-minute (sometimes much longer) provisioning pipeline before that new capacity exists at all — and that gap is exactly what Part 4 builds on.

<!-- what-is: what the cluster autoscaler does and doesn't fix -->
**What is... what a properly configured Cluster Autoscaler actually buys you, concretely?** It removes the need for a human to manually watch for `Pending` Pods and provision nodes by hand — the "add a fourth GPU node" step from Session 5.4's worked scenario, automated. What it does *not* buy you is instant capacity: it fixes the *toil* of node provisioning, not the *physics* of how long a GPU node genuinely takes to become ready. Relying on it alone, with no other mitigation, to absorb a sudden GPU-workload traffic spike means genuinely accepting that gap as your worst-case latency during a spike — which is exactly the trade-off Part 4 examines directly.

### Core takeaway

The Cluster Autoscaler reacts to `Pending` Pods, not to utilization percentages, and adds or removes whole nodes accordingly. For GPU node pools specifically, the time between "Pod triggers scale-up" and "new capacity is actually schedulable" is minutes, not seconds — a fundamentally different number than CPU-node scale-up, and one that has to be designed around explicitly rather than assumed away.

---

## Part 4: Why Autoscaling Inference Workloads Is a Genuinely Different Problem

Parts 1–3 described three real, useful mechanisms — and all three were designed against an implicit mental model of a stateless CPU web service: fast-booting replicas, a CPU/memory metric that tracks load reasonably well, and node provisioning measured in seconds to low minutes. Model-serving inference workloads violate every one of those assumptions at once, and this is the part of the chapter that ties directly into this program's AI-infrastructure framing.

### Assumption 1 broken: replicas are not fast or cheap to bring up

A new replica of a stateless CPU web API is usually ready to serve traffic within seconds of being scheduled — pull a small image, start a process, pass a readiness probe. A new replica of a model-serving Pod has to, in sequence: get scheduled (which, per Part 3, may itself require waiting for an entire new GPU node to provision), initialize GPU drivers and CUDA context, and **load a multi-gigabyte (sometimes tens-of-gigabytes) model's weights into GPU memory** before it can serve a single real request. That load step alone is routinely tens of seconds to several minutes depending on model size and storage throughput — and it happens on *every* new replica, every time, regardless of how fast the underlying node was to provision. This full chain — new node, GPU init, model load — is the **cold-start cost** of scaling an inference workload, and it stacks directly on top of the GPU-node provisioning delay from Part 3 when a scale-up event also requires new nodes.

### Assumption 2 broken: CPU utilization doesn't predict inference load well

An inference replica's CPU usage is frequently low and roughly flat regardless of how loaded it actually is — the real bottleneck resource is the **GPU**, and even GPU utilization percentage is an imperfect proxy for the metric that actually matters to users: how long a request waits before it's served. HPA's default CPU-based metric, applied unmodified to an inference Deployment, will frequently fail to scale up at all during a real traffic spike (CPU never crosses the threshold) or scale on a signal that lags the thing actually degrading — exactly Part 1's "custom metrics exist for a reason" point, now concrete. The metrics that actually predict user-facing inference degradation are things like **queue depth** (how many requests are waiting to be served), **requests-in-flight** (how many are actively being processed against a known per-replica capacity), and **GPU utilization** itself pulled from a metrics exporter — none of them are what HPA watches out of the box.

### Assumption 3 broken: the scale-up lag is now the headline risk, not a footnote

Put Parts 1–3 together against a genuine inference traffic spike and the failure mode becomes obvious: demand rises sharply, the chosen metric (ideally queue depth, not CPU) eventually crosses its threshold, HPA computes a higher desired replica count — and then the actual new capacity takes minutes to become real: minutes for a new GPU node if one's needed (Part 3), plus tens of seconds to minutes more for GPU init and model load (cold start) before that replica can take traffic at all. During that entire window, every request already in flight is queuing behind capacity that doesn't exist yet. For a stateless web API this same gap is seconds and usually unnoticed; for GPU-backed inference it is long enough to be a real, user-visible latency or error-rate event, not a rounding error — this is the single fact that separates "I've configured HPA before" from "I can be trusted to autoscale a production inference service."

### The real trade-off: a warm pool vs. slow reactive scale-up

There is no mechanism-level fix for cold-start and node-provisioning lag — you cannot make a GPU node boot instantly or a multi-gigabyte model load faster than its actual I/O and initialization time allow. The lever that's actually available is a genuine trade-off, and an architect has to own it explicitly rather than let it default by accident:

- **Over-provision a warm pool** — keep some number of GPU replicas running and model-loaded at all times, above what steady-state traffic strictly requires, so a spike is absorbed by already-warm capacity while the autoscaler works on provisioning more in the background. This costs real, continuous money for GPU capacity that may sit partially idle much of the time — an idle-but-claimed GPU is exactly the visible cost Session 5.4 flagged, deliberately accepted here as insurance.
- **Scale reactively and accept the lag** — run leaner, let the autoscaler react to real demand, and accept that a sharp, unpredicted spike means a real window of degraded latency or dropped requests while capacity catches up.

Neither option is universally "correct." A latency-SLA-bound customer-facing inference endpoint with spiky, hard-to-predict traffic usually justifies real warm-pool spend. A batch or asynchronous inference workload that can tolerate a multi-minute queue with no user staring at a spinner usually doesn't need one at all — reactive, cost-minimizing scaling is the right call there. **Predictive/scheduled scaling** (pre-warming ahead of a known traffic pattern — a product launch, a daily peak hour) is a middle path worth naming honestly: useful when the pattern is genuinely predictable, useless against a spike that isn't.

<!-- what-is: what "designing for this" concretely looks like -->
**What is... what an architect actually does with this trade-off, concretely?** Pick the metric deliberately (queue depth or requests-in-flight over raw CPU, for an inference workload), size a warm pool deliberately based on the honest cost of under-provisioning during your worst realistic spike versus the honest cost of the idle GPU capacity sitting there most of the time, and never assume the Cluster Autoscaler alone closes that gap fast enough for a latency-sensitive service — because, per Part 3, it structurally can't for GPU node pools. This is exactly the reasoning this session's project has you work through concretely against a real HPA-plus-custom-metrics design.

---

## A Worked Scenario: The Traffic Spike That Outran the Autoscaler

An inference service runs 3 GPU replicas, HPA configured on CPU utilization at a 60% target, `minReplicas: 3`, `maxReplicas: 12`, on a GPU node pool with no warm buffer beyond the 3 already-running replicas. A marketing push drives a 6x traffic spike in under two minutes.

CPU utilization on the existing 3 replicas barely moves — the GPUs are saturated well before CPU is, exactly Part 4's "CPU doesn't predict inference load" problem. HPA never fires. Meanwhile, queue depth on those 3 replicas balloons, and end users start seeing multi-second to multi-minute response times, with no scale-up event happening at all, because the only metric being watched isn't the one actually degrading.

An on-call engineer investigates, finds GPU utilization pegged at 100% and CPU unremarkable, and manually reconfigures the HPA to scale on a custom `requests_in_flight` metric instead. The new HPA config correctly computes that 9 replicas are needed and requests them — but the GPU node pool only had capacity for 3 nodes provisioned; the Cluster Autoscaler now has to provision new GPU nodes for the other 6 replicas, which takes several minutes per Part 3, and each new replica additionally has to load the model before serving traffic per Part 4's cold-start cost. Total time from "traffic spike begins" to "service is genuinely caught up" is well over ten minutes — an outage-grade user experience, not a graceful autoscaling event.

The postmortem's real finding isn't "HPA is broken" — it's that the team scaled on the wrong metric (CPU instead of a queue/GPU-utilization signal) and ran with zero warm buffer above steady-state on a workload with genuinely slow scale-up physics. The fix going forward: switch the HPA's metric to `requests_in_flight` permanently, and deliberately provision a small warm buffer (say, 5 replicas instead of 3 as the floor) sized against the worst realistic spike the team is willing to pay to protect against — exactly the trade-off Part 4 describes, now made concrete by an incident instead of a hypothetical.

---

## Points to Remember

- **HPA changes replica count**, computed from `ceil(currentReplicas × (currentMetricValue / targetMetricValue))`, checked periodically with a tolerance band and an asymmetric stabilization window (scale up fast, scale down cautiously). By default it only sees CPU/memory — custom/external metrics (queue depth, GPU utilization, requests-in-flight) require deliberately wiring in a metrics adapter.
- **VPA changes a Pod's own requests/limits** based on observed real usage — but applying a new recommendation to a running Pod in `Auto` mode requires evicting and recreating it, a real disruption with a real cold-start cost, which is exactly why recommendation-only (`Off`) or apply-at-creation-only (`Initial`) modes are common deliberate choices.
- **Never point HPA and VPA at the same metric for the same workload** — their corrective actions change the very signal the other is reacting to, producing flapping or an undefined steady state rather than convergence.
- **The Cluster Autoscaler reacts to `Pending` Pods, not utilization percentages**, adding/removing whole nodes. GPU node provisioning is a materially slower operation than CPU-node provisioning — driver/device-plugin init alone can take minutes — a physical constraint no autoscaler configuration can wish away.
- **Inference workloads break every standard autoscaling assumption at once**: replicas are slow and expensive to bring up (GPU node boot plus model-load cold start, not seconds), CPU utilization is frequently the wrong metric (queue depth/requests-in-flight/GPU utilization predict load far better), and the resulting scale-up lag is a genuine, user-facing risk rather than a rounding error — which is why a deliberately sized warm pool of already-loaded replicas, weighed honestly against its own idle-capacity cost, is a real architectural lever, not an optional nicety.
- **The Core/Pro framing applies here too:** knowing what each of the three autoscalers does and where they conflict is Core-path fluency. Designing the metric choice, warm-pool sizing, and scale-up-lag trade-off for a real GPU-backed model-serving Deployment is the Pro-path, architect-owned extension this session's project takes on directly.

---

## Quick Check: Fill in the Blanks

1. HPA computes desired replicas as `ceil(currentReplicas × (currentMetricValue / __________))`.
2. Applying a VPA recommendation to a running Pod in `Auto` mode requires __________ and recreating that Pod, since Kubernetes has no live in-place resource resize triggered by VPA.
3. HPA and VPA should never be configured to act on the __________ metric for the same workload, because their corrective actions interfere with each other's input signal.
4. The Cluster Autoscaler's trigger to add a node is a Pod stuck in the __________ state, not a utilization percentage crossing a threshold.
5. For inference workloads, __________ or requests-in-flight is usually a better HPA scaling metric than raw CPU utilization, because CPU often stays flat while the GPU is actually saturated.

**Answers:** 1. targetMetricValue (target value) — 2. evicting — 3. same — 4. Pending — 5. queue depth

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-06/session-6.3-quiz.md`](../../assessments/quizzes/week-06/session-6.3-quiz.md) · Answer key: [`assessments/answer-keys/week-06/session-6.3-quiz-answers.md`](../../assessments/answer-keys/week-06/session-6.3-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk me through HPA's core scaling formula, and explain why it has a tolerance band and an asymmetric stabilization window instead of scaling on every single metric sample."*
2. *"Why can't VPA resize a running Pod's resources in place, and what does that mean for how you'd actually deploy it against a stateful or expensive-to-restart workload?"*
3. *"Explain exactly why running HPA and VPA against the same metric on the same workload is dangerous — what specifically goes wrong, mechanically?"*
4. *"A GPU-requesting Deployment's HPA fires, computing that it needs 6 more replicas — walk me through everything that has to happen, in order, before those replicas can actually serve traffic, and roughly how long each step realistically takes."*
5. *"As an architect, how would you decide whether a given inference service needs a warm pool of pre-loaded replicas, versus relying on reactive autoscaling alone?"*

---

## Core path — guided activity

**HPA Decision-Loop Simulator.** You'll implement a small, stdlib-only Python program that replays a time series of metric samples through HPA's actual scaling formula — including the tolerance band and the scale-down stabilization window — and prints the replica count decision at every tick, so you can see exactly when and why HPA would (and wouldn't) act. Full instructions: [`codebase/exercises/week-06/session-6.3/`](../../codebase/exercises/week-06/session-6.3/).

## Pro path — extended challenge

**Autoscaler Showdown: CPU-Based vs. Queue-Depth-Based Scaling for Inference.** You'll simulate the same synthetic inference-traffic spike against two different scaling strategies — a CPU/utilization-style HPA and a queue-depth-based custom scaler — both constrained by a realistic GPU node boot-and-model-load delay, and compare how much backlog (a proxy for user-facing latency) and how much replica-cost each strategy actually produces. This is the concrete, quantified version of Part 4's warm-pool trade-off.

## What's next

Session 6.4 — **Model Serving Patterns** — picks up directly from this chapter's cold-start and warm-pool discussion, and looks at the KServe/Triton/Seldon-style architectures purpose-built around exactly this problem: serving a model isn't "just another Deployment."
