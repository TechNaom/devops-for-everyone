# Session 5.4: Scheduling AI Workloads

**Week:** 5 — Kubernetes Fundamentals
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 5.2 taught you that a Pod is the smallest thing Kubernetes schedules, and that the scheduler's job is to pick a node for it. What that chapter deliberately left out is *how* the scheduler decides a node has room — and "has room" turns out to be a precise, mechanical question with real, sharp edges once you're scheduling GPU-hungry AI workloads instead of a stateless web API.

This chapter is about the mechanism the scheduler and the kubelet actually use to answer "does this node have room, and what happens if a Pod tries to use more than it was promised": **resource requests and limits**, the **Quality of Service (QoS) classes** they produce, and the specific, more rigid way Kubernetes exposes **GPUs** as a schedulable resource. Get this wrong on a CPU-only web service and you get a slow afternoon of debugging. Get it wrong on a GPU training job and you get a Pod stuck `Pending` for hours because it's asking for something no node in your cluster can give it — or, worse, a job that *does* schedule but silently starves every other workload sharing that node. This is the chapter where "I understand Kubernetes objects" turns into "I can reason about whether my cluster can actually run what I'm asking it to run."

---

## Part 1: Requests and Limits — The Actual Mechanism

Every container in a Pod can declare two separate numbers for each resource (CPU and memory being the two that matter most): a **request** and a **limit**. They are not two words for the same idea, and conflating them is the single most common resource-management mistake in Kubernetes.

```yaml
resources:
  requests:
    cpu: "500m"
    memory: "256Mi"
  limits:
    cpu: "1"
    memory: "512Mi"
```

### Requests: what the scheduler uses to place you

A **request** is the amount of a resource the container is guaranteed to get — and, critically, it's the number the **scheduler** uses at Pod-creation time to decide which nodes are even eligible. The scheduler looks at every node's *allocatable* capacity minus the sum of requests already promised to Pods already placed there, and only considers a node a candidate if it has enough *unclaimed request* headroom to cover this new Pod's requests. This is a purely arithmetic, admission-time check — it has nothing to do with how busy a node's CPU actually is right now. A node sitting at 90% real CPU utilization, but with a lot of *unclaimed* request headroom (because the Pods running on it requested more than they're currently using), is still considered schedulable. A node sitting nearly idle, but which has already had all its request-capacity promised to other Pods, is not. This trips people up constantly: "the node isn't busy, why won't my Pod schedule there?" The answer is almost always that the node's requests are fully booked, even if actual usage is low.

Once a Pod is running, `requests` also has a second, quieter job: it's the *minimum* the kubelet tries to protect for that container under contention. Setting requests honestly — close to a workload's real steady-state need — is what makes the entire scheduling model work; setting them too low "to get scheduled more easily" doesn't make more resources exist, it just means the node the scheduler thought had room might actually be oversubscribed on real usage, and something will suffer for it once every Pod on that node gets busy at the same time.

### Limits: the hard ceiling, and why CPU and memory enforce it completely differently

A **limit** is the ceiling a container is not allowed to cross at runtime — but *how* that ceiling gets enforced is different for CPU and memory, and this difference is one of the most commonly confused facts in all of Kubernetes.

**Memory limits are enforced by killing the process.** Memory is not a resource you can "slow down" access to — a process either has the memory it's trying to allocate or it doesn't. When a container's memory usage crosses its `limits.memory`, the kernel's cgroup memory controller triggers an **OOM kill**: the container's process is killed outright, immediately, with no warning. `kubectl describe pod` will show `OOMKilled` as the last termination reason, and depending on the Pod's restart policy, it comes back up and, if the underlying memory pressure is still there, gets OOM-killed again — a real, recognizable crash loop with a very specific signature.

**CPU limits are enforced by throttling, not killing.** CPU is fundamentally different from memory: it's a *rate* resource, not a fixed pool, and the kernel can simply give a process less of it over time instead of terminating anything. When a container tries to use more CPU than its `limits.cpu` allows within a scheduling period, the Linux CFS (Completely Fair Scheduler) bandwidth controller **throttles** it — the container's process keeps running, but gets denied CPU time for the remainder of that period once it's used its allotted share, then resumes. Nothing crashes. Nothing restarts. The container just gets slower — sometimes dramatically, invisibly, and without a single error in its own logs — which makes CPU throttling a much sneakier failure mode to diagnose than an OOM kill, precisely because there's no crash to point at. (`kubectl top` alongside cgroup throttling metrics, where your metrics stack exposes them, is how you actually catch this.)

<!-- what-is: CPU throttling vs memory OOM-kill, side by side -->
**What is... the practical difference this makes when you're setting these numbers?** If you set a memory limit too low, you get a visible, discrete failure (OOMKilled, pod restarts) — annoying, but obvious. If you set a CPU limit too low, you get a workload that silently runs slower than it should, with no crash and no obvious signal pointing at the cause, which is exactly the kind of failure this program keeps warning you about (Session 2.5's silent-GPU-fallback problem is the same shape of bug, one layer up the stack). The practical lesson: be more conservative — set CPU limits with real headroom above expected peak usage, or in many real clusters, skip a CPU *limit* entirely for latency-sensitive services and rely on `requests` alone plus the QoS behavior described next, precisely because throttling is so much harder to notice than an outright crash.

### The Core takeaway

Every developer needs to internalize this much before writing a single resource block: `requests` decides *where* your Pod can go; `limits` decides what happens to it once it's there and misbehaving; memory limit violations kill the process; CPU limit violations throttle it instead. Those four sentences resolve most "why did my Pod get killed" and "why is my Pod slow for no reason" incidents before you ever open a metrics dashboard.

---

## Part 2: Quality of Service (QoS) Classes — Why Setting Requests/Limits Deliberately Actually Matters

Kubernetes derives a **Quality of Service (QoS) class** for every Pod automatically, purely from how its containers' `requests` and `limits` are set — you never set QoS directly, but it's determined the instant you decide how (or whether) to fill in those fields, and it has real, concrete consequences under pressure.

- **Guaranteed** — every container in the Pod has `limits` set, and for every resource, `requests` equals `limits` exactly. This is the strongest guarantee Kubernetes can offer: the Pod gets exactly the resources it asked for, no more, no less, and it's the *last* thing evicted under node pressure.
- **Burstable** — at least one container has a `requests` set that's below its `limits` (or has `requests` without a matching `limits`), for at least one resource. This is the common middle ground: a workload gets a guaranteed floor, with room to burst above it when the node has spare capacity, but no absolute guarantee of that extra room.
- **BestEffort** — no container in the Pod sets `requests` or `limits` for *any* resource, at all. This Pod gets whatever's left over after the scheduler honors the requests everyone else made, and nothing is protected for it.

### Why this matters concretely: eviction order under pressure

QoS class isn't just a label — it's the exact priority order the kubelet uses when a node runs low on a resource (memory pressure is the classic trigger) and has to reclaim it by evicting Pods. The kubelet evicts **BestEffort Pods first**, then **Burstable Pods** (specifically, the ones using the most resource beyond their requests are targeted first within that tier), and evicts **Guaranteed Pods last**, only if the node is in genuinely dire shape and nothing else is left to reclaim.

This is a real, practical, everyday reason to set requests and limits deliberately instead of skipping them "because it's easier" or "because I don't know the right numbers yet." A Pod with no resource fields at all isn't neutral — it's actively volunteering to be the first thing killed the moment its node gets tight on memory, regardless of how important that workload actually is. For a training job that can checkpoint and resume, that might be an acceptable trade-off you're making deliberately. For a Pod serving live inference traffic, it's an outage waiting to happen, and the fix isn't a bug fix — it's just filling in a `resources` block you never bothered to write.

<!-- what-is: how to pick a QoS class deliberately -->
**What is... choosing a QoS class on purpose, rather than by accident?** Guaranteed is right when a workload's resource needs are well-understood and stable, and you genuinely need it protected — a production model-serving Pod is a good candidate. Burstable is right for most everyday workloads: give it a sane floor via `requests`, allow some burst room via a higher `limits`, and accept that under real pressure it might get squeezed before a Guaranteed Pod would. BestEffort should be a conscious choice for genuinely low-priority, easily-restartable work (a batch job you're fine losing and re-running), never the default state you land in because you forgot to think about it.

---

## Part 3: GPU Resource Scheduling — Whole GPUs, Not Fractional Ones

Everything in Parts 1 and 2 applies to CPU and memory the same way regardless of workload. GPUs are exposed to Kubernetes through a genuinely different mechanism, with a genuinely different, more rigid constraint — and this is the part of the chapter that ties directly into this program's AI-infrastructure framing.

### How a GPU becomes a schedulable resource at all

Kubernetes has no built-in knowledge of what a GPU is. A **device plugin** — for NVIDIA hardware, the NVIDIA device plugin for Kubernetes — runs on each GPU-equipped node and does two things: it discovers the physical GPUs present on that node, and it advertises them to the Kubernetes API as an **extended resource** on the node object, conventionally named `nvidia.com/gpu`, with a count equal to however many physical GPUs that node has. Once that's advertised, a Pod requests a GPU exactly the way it requests CPU or memory — as an entry in its `resources` block:

```yaml
resources:
  requests:
    nvidia.com/gpu: 1
  limits:
    nvidia.com/gpu: 1
```

Note something already unusual about that snippet: `requests` and `limits` for `nvidia.com/gpu` are required to be equal. Kubernetes treats extended resources like GPUs as **integer, non-compressible** resources — there's no such thing as "request 0.5 GPUs and let it burst to 1" the way there is for CPU, because the underlying scheduling primitive doesn't support fractional counts at all.

### The key difference from CPU/memory: no subdivision by default

CPU is exposed in millicores specifically so many Pods can share one physical core in fine-grained slices, and memory is exposed in bytes so many Pods can share a node's RAM pool. **GPUs, by default, are not subdivided this way at all.** A Pod requesting `nvidia.com/gpu: 1` is claiming an entire physical GPU, exclusively, for as long as it runs — even if that Pod's actual workload only ever uses 10% of that card's compute and memory. There is no built-in Kubernetes concept of "half a GPU" or "GPU millicores" the way there is for CPU. This is a real, practical scheduling limitation worth internalizing explicitly: on a node with 4 physical GPUs, you can run at most 4 Pods that each request one GPU, full stop, no matter how underutilized each one's actual GPU usage turns out to be — a very different economics story than CPU or memory scheduling, and a direct, concrete reason GPU capacity planning in AI infrastructure gets taken so seriously (Week 11's FinOps content picks this exact thread back up from a cost angle).

It's worth being honest about the edges of this, without overclaiming specifics: fractional or shared GPU access *does* exist in the broader ecosystem — NVIDIA's Multi-Instance GPU (MIG) hardware-level partitioning on supported cards, and time-slicing or virtualization approaches offered by specialized vendor tooling and some device-plugin extensions. These are real, but they are additions on top of the default model, each with its own trade-offs and hardware/driver requirements, not something you get automatically the moment you write `nvidia.com/gpu: 1` into a manifest. The default, out-of-the-box behavior — the one every AI-infrastructure engineer needs to have correct in their head first — is whole-GPU, exclusive scheduling.

<!-- what-is: why this constraint is more than a technical footnote -->
**What is... the practical consequence of "no fractional GPU by default"?** It means GPU scheduling decisions are much coarser-grained than CPU/memory decisions. You can't quietly overcommit a GPU node the way teams routinely overcommit CPU (setting `requests` well below `limits` on the bet that not everyone bursts simultaneously) — a GPU is claimed entirely or not at all. This pushes real architectural decisions upstream: batching multiple models onto one GPU-serving process instead of one Pod per GPU per model, right-sizing how many GPU Pods you actually run versus how many GPUs you provision, and treating an idle-but-claimed GPU as a real, visible cost rather than a rounding error — all workload-design and cost questions this default constraint forces onto the table.

---

## Part 4: Worked Example — Scheduling a GPU Training Pod

Put Parts 1–3 together against a concrete manifest and reason through exactly what the scheduler does with it.

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: finetune-job
  labels:
    app: finetune-job
spec:
  restartPolicy: Never
  containers:
    - name: trainer
      image: registry.example.com/ai-training:1.4.0
      command: ["python", "train.py", "--epochs", "3"]
      resources:
        requests:
          cpu: "4"
          memory: "16Gi"
          nvidia.com/gpu: 1
        limits:
          cpu: "4"
          memory: "20Gi"
          nvidia.com/gpu: 1
```

Walk through what the scheduler actually does with this, step by step.

**Step 1 — filter to eligible nodes.** The scheduler's first job is a hard filter, not a scoring pass: which nodes even *could* run this Pod. For CPU and memory, that means: does the node have at least 4 unclaimed CPU cores and 16Gi of unclaimed memory in its allocatable-minus-already-requested budget. For the GPU line, the filter is far stricter — the node must advertise the extended resource `nvidia.com/gpu` at all (meaning the NVIDIA device plugin is running there and has discovered physical GPUs), and it must have at least 1 whole unit of that resource still unclaimed by other Pods. A node with 8 idle CPU cores and 64Gi of free memory, but zero GPUs, or a node whose single GPU is already claimed in full by another Pod's `nvidia.com/gpu: 1` request, fails this filter completely — no partial credit, no "well it's only using half the GPU really" negotiation. Only nodes passing all three checks together move to the next stage.

**Step 2 — score and pick among eligible nodes.** Among nodes that passed the filter, the scheduler applies scoring plugins (spreading load, respecting affinity/anti-affinity rules, and similar) to pick the best candidate — but this stage only ever runs against nodes that already cleared the hard resource filter from Step 1.

**Step 3 — bind, and what runs where.** The Pod gets bound to the chosen node, the kubelet there pulls the image and starts the container, and the GPU device plugin's node-level machinery (working with the container runtime) exposes that specific physical GPU device inside the container — the same driver-bridge problem Session 2.5 previewed in the context of plain containers, now handled by Kubernetes' device-plugin framework specifically. This Pod, per Part 2's rules, is **Guaranteed** QoS: every resource has `requests` equal to `limits`. Under node pressure, it would be the last thing evicted.

### What happens if no eligible node exists

This is the outcome worth understanding clearly, because it's a real, common, and genuinely confusing state for anyone new to GPU scheduling: if no node in the cluster currently has a free GPU to offer — every GPU node's `nvidia.com/gpu` capacity is already fully claimed by other Pods, or the cluster simply has no GPU nodes at all — the Pod does not fail, error out, or get rejected. It is accepted by the API server and sits in the **`Pending`** state, indefinitely, until a node with a free GPU becomes available (another GPU Pod completes and releases its claim, or the cluster autoscaler provisions a new GPU node).

`kubectl get pods` shows `Pending` with no further detail; `kubectl describe pod finetune-job` is where the real diagnosis lives — its `Events` section reports something like `0/6 nodes are available: 6 Insufficient nvidia.com/gpu`, which is Kubernetes' scheduler explicitly telling you every node it looked at failed the GPU-availability filter from Step 1. This is not a crash, not a misconfiguration in the usual sense, and not something `kubectl logs` will show you anything about at all — the container has never started, so there are no application logs to check. It is purely and exactly a capacity problem: you asked for a resource the cluster cannot currently supply, and the fix is either capacity (add a GPU node, or wait for one to free up) or demand (reduce how many GPU Pods you're trying to run concurrently) — never a code or manifest fix, once you've confirmed the manifest itself is correctly formed.

---

## A Worked Scenario: The GPU Job That Wouldn't Schedule

A team submits a batch of five fine-tuning jobs, each requesting `nvidia.com/gpu: 1`, to a cluster with three GPU-equipped nodes, one GPU each. The first three jobs schedule and start running within seconds. The fourth and fifth sit in `Pending`.

An engineer, new to GPU scheduling, assumes something is broken — maybe the device plugin crashed, maybe there's a manifest typo. `kubectl describe pod finetune-job-4` shows the real story in its Events: `0/3 nodes are available: 3 Insufficient nvidia.com/gpu`. Nothing is broken. All three GPUs are legitimately claimed, in full, by the three jobs already running — this is exactly the "no fractional GPU by default" constraint from Part 3 doing precisely what it's designed to do. The fourth and fifth jobs will schedule automatically the moment one of the first three completes and releases its GPU claim, with zero intervention needed.

The team has two real options, and the choice is an architectural one, not a bug fix: wait for capacity to free up naturally (fine if the jobs are not urgent and the queue will drain on its own), or add GPU capacity — provision a fourth GPU node, if the cluster has autoscaling configured for a GPU node pool, or manually if not. What they should *not* do is treat `Pending` as an error state to panic over; it's the scheduler correctly reporting that current demand exceeds current supply, exactly the behavior described in Part 4, and the same diagnostic sequence — check `kubectl describe pod`, read the Events section, confirm it's a genuine `Insufficient nvidia.com/gpu` capacity message rather than anything else — is what Session 5.5's broken-deployment deep dive builds on directly.

---

## Points to Remember

- **`requests` is what the scheduler uses to decide where a Pod fits** — an admission-time arithmetic check against a node's unclaimed request capacity, not a measure of how busy a node's real usage currently is. `limits` is the hard runtime ceiling a container can't exceed.
- **Memory limits are enforced by an OOM kill; CPU limits are enforced by throttling, not killing** — a genuinely important, commonly confused distinction. A too-low memory limit produces a visible crash loop; a too-low CPU limit produces silent, hard-to-diagnose slowness with no error at all.
- **QoS class (Guaranteed, Burstable, BestEffort) is derived automatically from how requests/limits are set**, and it directly determines eviction order under node pressure: BestEffort evicted first, then Burstable, Guaranteed last — a real, practical reason to set these fields deliberately rather than skip them.
- **GPUs are exposed via a device plugin as an extended resource** (`nvidia.com/gpu`), and by default are **not subdivided the way CPU/memory are** — a Pod requesting 1 GPU gets a whole GPU, exclusively, regardless of how much of it the workload actually uses. Fractional GPU sharing exists (MIG, vendor time-slicing tooling) but is an addition on top of this default, not the default itself.
- **A Pod requesting a GPU can only be scheduled onto a node currently advertising a free one** — if none exists anywhere in the cluster, the Pod does not error, it sits `Pending` indefinitely, and `kubectl describe pod` (specifically its Events, e.g. `Insufficient nvidia.com/gpu`) is where you confirm that's genuinely what's happening, not a misconfiguration.
- **The Core/Pro framing applies here too:** knowing what `requests`/`limits` do, and reading a `Pending` Pod's Events correctly, is Core-path fluency every developer running workloads on a shared cluster needs. Deciding QoS class deliberately per workload, and designing GPU-capacity and bin-packing strategy across a whole cluster to avoid stranded, idle-but-claimed GPUs, is the Pro-path, architect-owned extension — exactly what this session's project takes on.

---

## Quick Check: Fill in the Blanks

1. A Pod's __________ value is what the scheduler uses at admission time to decide which nodes have enough unclaimed capacity for it.
2. Exceeding a container's memory limit results in the process being __________, while exceeding its CPU limit results in the process being throttled instead.
3. A Pod with no `requests`/`limits` set on any container at all is in the __________ QoS class, and is evicted first under node pressure.
4. GPUs are exposed to Kubernetes as an __________ resource (e.g. `nvidia.com/gpu`) via a device plugin, and by default cannot be requested in fractional amounts.
5. A Pod requesting a GPU when no node currently has one free does not error — it stays in the __________ state until capacity frees up or is added.

**Answers:** 1. requests — 2. OOM-killed (killed) — 3. BestEffort — 4. extended — 5. Pending

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-05/session-5.4-quiz.md`](../../assessments/quizzes/week-05/session-5.4-quiz.md) · Answer key: [`assessments/answer-keys/week-05/session-5.4-quiz-answers.md`](../../assessments/answer-keys/week-05/session-5.4-quiz-answers.md)

Interview-style questions for this topic:

1. *"Explain the difference between what happens when a container exceeds its memory limit versus its CPU limit — why are they enforced so differently?"*
2. *"Walk me through the three QoS classes and explain, concretely, why a Pod with no resource fields set at all is a real operational risk, not just an oversight."*
3. *"Why can't you request half a GPU the way you can request half a CPU core in Kubernetes? What's actually different about how GPUs are exposed as a resource?"*
4. *"A GPU-requesting Pod has been stuck in `Pending` for twenty minutes. Walk me through exactly how you'd confirm why, and what your options are once you've confirmed it."*
5. *"As an architect, how would you reduce the odds of GPUs sitting idle-but-claimed across your cluster, given that Kubernetes won't subdivide them for you automatically?"*

---

## Core path — guided activity

**Simplified Scheduler Simulator.** You'll implement a small, stdlib-only Python program that simulates the scheduler's placement logic: given a list of nodes (each with available CPU/memory/GPU capacity) and a list of Pods (some requesting GPUs), determine which node, if any, each Pod could be scheduled on — correctly enforcing the "no fractional GPU" rule from Part 3. Full instructions: [`codebase/exercises/week-05/session-5.4/`](../../codebase/exercises/week-05/session-5.4/).

## Pro path — extended challenge

You'll extend the same simulator with basic **bin-packing** logic: instead of placing each Pod on the first node with room, place Pods to minimize the number of nodes actually in use, so idle nodes can genuinely be scaled down — a real, cost-relevant scheduling consideration that Week 11's FinOps content builds on directly.

## What's next

Session 5.5 — **Debugging a Broken Deployment** — walks through a real, worked Kubernetes troubleshooting session, and picks up directly from this chapter's `Pending`-Pod diagnostic sequence.
