# Session 6.5: Multi-Tenancy on Shared GPU Clusters

**Week:** 6 — Kubernetes at Production Scale
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 5.4 established a hard, physical fact about GPUs: they are whole, non-fractional, exclusively-claimed resources — a node with 8 GPUs can run at most 8 Pods that each request one, full stop. That chapter looked at the problem from a single team's point of view: does *my* Pod get scheduled. This chapter asks the question a real organization actually has to answer: what happens when **multiple teams** are all pointing GPU-hungry workloads at the *same* physical pool of hardware, all at once, all convinced their work is the priority.

GPUs are scarce and expensive in a way CPU and memory rarely are — a single high-end GPU can cost more than an entire rack of commodity CPU servers, and most organizations buy far fewer of them than every team would ideally want. That scarcity creates a specific, recurring operational problem with two equally bad failure modes. An **idle, claimed GPU** — reserved by a team's Pod but sitting mostly unused — is not a neutral, harmless waste; on hardware this expensive, idle time is money burning in real time, every hour, whether or not anyone notices. A **starved team** — one that genuinely needs GPU capacity and can't get it because another team is holding more than its fair share — is blocked work, missed deadlines, and a real business cost on the other side of the same coin. Multi-tenancy on a shared GPU cluster is the set of Kubernetes mechanisms that exist specifically to keep both of those failure modes in check at the same time: **Namespaces** to draw a boundary between teams, **ResourceQuota** to cap what each boundary can consume in total, **LimitRange** to keep any single Pod from asking for an unreasonable slice, and **PriorityClasses with preemption** to decide who wins when demand genuinely exceeds supply, on purpose, instead of by accident of arrival order.

Get this right and multiple teams share one expensive cluster productively, each with a predictable, defensible slice of capacity. Get it wrong — no quotas at all, or a preemption scheme nobody actually reasoned through — and you get exactly the two failure modes above: a cluster that's simultaneously "full" on paper and wasteful in practice, with whichever team submitted first (or shouts loudest) getting the GPUs, and everyone else blocked.

---

## Part 1: Namespaces — The Tenancy Boundary

Everything else in this chapter attaches to a **Namespace**, so it's worth being precise about what a Namespace actually is and isn't before layering quotas and priorities on top of it.

A Namespace is a Kubernetes object that creates a **logically isolated scope** for names and for policy — most Kubernetes objects (Pods, Deployments, Services, ConfigMaps, ResourceQuotas, LimitRanges) live *inside* exactly one Namespace, and two objects with the same name can coexist peacefully in two different Namespaces without colliding. In a shared-cluster, multi-team setup, the conventional pattern is one Namespace per team (or per team-per-environment) — `research`, `inference-serving`, `platform-experiments` — giving each team a scope that's theirs to operate in, that RBAC can restrict access to, and that quota and limit policy (Parts 2 and 3) can attach to.

**What a Namespace is *not*, and this matters a lot on a shared GPU cluster:** it is not a hard resource boundary on its own, and it provides zero network or resource isolation by default. Two Pods in two different Namespaces, with no quota configured, are still competing for the exact same underlying node capacity — a Namespace by itself doesn't stop the `research` namespace from consuming every GPU in the cluster, leaving `inference-serving` with nothing. A Namespace is a **naming and policy-attachment boundary**, not an enforcement mechanism — the enforcement is Part 2 and Part 3's job entirely.

<div class="what-is">
<span class="label">What is... a Namespace, precisely?</span>
A scope for object names and policy attachment — the "which team does this belong to, and what rules apply to it" boundary. It is the prerequisite every other mechanism in this chapter attaches to, but on its own it enforces nothing: no CPU/memory/GPU cap, no network isolation, no automatic fairness. Treating "we created namespaces for each team" as if it solved multi-tenancy is one of the most common and consequential mistakes teams make setting up a shared cluster — it's step one of a multi-step story, not the whole story.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A Namespace is a scope for object names and policy attachment — most Kubernetes objects live inside exactly one Namespace.</li>
<li>The conventional shared-GPU-cluster pattern is one Namespace per team.</li>
<li>A Namespace, by itself, enforces zero resource limits — it is a prerequisite for Parts 2–4's mechanisms, not a substitute for them.</li>
</ul>
</div>

---

## Part 2: ResourceQuota — Capping the Total a Namespace Can Consume

A **ResourceQuota** is the object that turns a Namespace from a naming convention into an actual, enforced resource budget. It sets a **hard, cumulative cap** on the total amount of a resource every Pod *combined*, in that Namespace, is allowed to request — cpu, memory, GPU count, and even object counts like the number of Pods or PersistentVolumeClaims.

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: research-quota
  namespace: research
spec:
  hard:
    requests.cpu: "16"
    requests.memory: "64Gi"
    requests.nvidia.com/gpu: "4"
    requests.storage: "500Gi"
    pods: "10"
```

This says, in full: across *every* Pod in the `research` Namespace, combined, the sum of CPU requests can never exceed 16 cores, memory requests can never exceed 64Gi, GPU requests can never exceed 4, total requested storage across all PersistentVolumeClaims can never exceed 500Gi, and the Namespace can never contain more than 10 Pods at once. A new Pod's admission is checked against this budget the moment it's submitted — if admitting it would push any one of these cumulative totals past its hard cap, the Pod is **rejected outright at admission time**, before the scheduler is ever even consulted. This is a different, earlier gate than Session 5.4's scheduling filter: ResourceQuota either lets a Pod exist in this Namespace at all, or it doesn't; the scheduler's job of finding it a node only starts after that question is already settled.

<div class="what-is">
<span class="label">What is... the practical consequence of a cumulative, namespace-wide cap?</span>
It means a Namespace's ResourceQuota doesn't care whether one huge Pod or ten small ones consumed the budget — only the running total. This has a sharp, easy-to-miss edge: a genuinely tiny, reasonable Pod request can be rejected purely because everything admitted *ahead of it* in that Namespace already consumed the remaining headroom, even if the tiny Pod's own resource ask is completely unremarkable on its own. "My Pod is small, why was it rejected?" is almost always answered by checking `kubectl describe resourcequota` in that Namespace, not by re-examining the rejected Pod's own manifest.
</div>

<div class="real-world">
<span class="label">Why GPU count belongs on a ResourceQuota specifically</span>
<ul>
<li>CPU and memory quotas existed in Kubernetes long before GPU scheduling was common, and teams often set them up without ever revisiting them for GPU-heavy workloads.</li>
<li>An extended resource like <code>requests.nvidia.com/gpu</code> can be capped by a ResourceQuota exactly the same way cpu/memory can — and on a shared GPU cluster, this is arguably the single most important line in the whole manifest, since it's the one enforcing "your team gets at most N of the M physical GPUs in this shared pool," in writing, checked automatically on every Pod submission.</li>
<li>A cluster with per-team CPU/memory quotas but no GPU quota at all has, in practice, no real multi-tenancy protection for the one resource that matters most on an AI-infrastructure cluster — everything in Part 1's "idle GPU vs. starved team" framing rests on this specific line existing and being set deliberately.</li>
</ul>
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>ResourceQuota sets a hard, cumulative cap per Namespace across cpu, memory, GPU count, storage, and object counts like Pod count.</li>
<li>It's checked at admission time — before the scheduler is ever consulted — and it's the running total that matters, not any single Pod's own request.</li>
<li>A reasonable, small Pod can be rejected purely because the Namespace's quota headroom was already consumed by Pods admitted ahead of it.</li>
</ul>
</div>

---

## Part 3: LimitRange — Capping What Any Single Pod Can Ask For

ResourceQuota caps the *total*; **LimitRange** caps the *individual* — the largest single container's request/limit a Namespace will accept, checked independently of anything else already running there. The two mechanisms answer genuinely different questions, and a real cluster needs both.

```yaml
apiVersion: v1
kind: LimitRange
metadata:
  name: research-limits
  namespace: research
spec:
  limits:
    - type: Container
      defaultRequest:
        cpu: "1"
        memory: "4Gi"
      default:
        cpu: "2"
        memory: "8Gi"
      max:
        cpu: "8"
        memory: "32Gi"
        nvidia.com/gpu: "2"
```

`max` is a **per-pod ceiling**, not a namespace-wide budget: no single container in the `research` Namespace may request more than 8 CPU, 32Gi memory, or 2 GPUs, regardless of how much of the Namespace's overall ResourceQuota headroom is still unused. A container asking for 3 GPUs is rejected by LimitRange even if the Namespace's ResourceQuota has plenty of GPU headroom left — the two checks are independent, and a real cluster's admission controllers check **LimitRange first**: a Pod that fails its per-pod ceiling is rejected immediately, and ResourceQuota is never even consulted for it. `default` and `defaultRequest` solve a separate, quieter problem: a container that omits its `resources` block entirely doesn't get treated as "unbounded" — LimitRange silently injects these default values, so a Pod submitted with no resource fields at all still gets a sane, namespace-appropriate request/limit rather than landing in the BestEffort QoS class (Session 5.4, Part 2) by accident.

<div class="what-is">
<span class="label">What is... why a cluster needs both ResourceQuota AND LimitRange, not just one?</span>
ResourceQuota alone stops a Namespace from consuming more than its total budget, but it does nothing to stop one single, enormous Pod from legitimately consuming the *entire* budget by itself in one shot — a Namespace with a 4-GPU quota and no LimitRange would happily admit one Pod requesting all 4 GPUs at once, leaving zero room for anyone else on that team for as long as it runs. LimitRange alone stops any one Pod from being unreasonably large, but does nothing to stop a Namespace from being flooded with many small, individually-reasonable Pods that collectively exceed what the team should get. Together, they answer "how big can one thing be" and "how much can everything add up to" — two different, both-necessary questions.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>LimitRange <code>max</code> is a per-pod ceiling, checked independently of the Namespace's cumulative usage — and checked before ResourceQuota, not after.</li>
<li>LimitRange <code>default</code>/<code>defaultRequest</code> inject sane values into a Pod that omits its <code>resources</code> block, preventing an accidental BestEffort QoS Pod.</li>
<li>ResourceQuota and LimitRange solve genuinely different problems — total budget vs. per-Pod ceiling — and a real shared cluster needs both together, not either alone.</li>
</ul>
</div>

---

## Part 4: PriorityClasses and Preemption — Deciding Who Wins When Demand Exceeds Supply

Namespaces, ResourceQuota, and LimitRange all answer questions about *admission* — is this Pod even allowed to exist. None of them answer a question that's unavoidable the moment total demand across teams exceeds the physical GPU pool: when there genuinely isn't enough capacity for everyone who's been admitted, **who gets it**? That's what **PriorityClass** and **preemption** are for.

A `PriorityClass` is a cluster-scoped object assigning an integer priority value to Pods that reference it by name. Higher value means higher priority.

```yaml
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata:
  name: inference-critical
value: 1000000
preemptionPolicy: PreemptLowerPriority
globalDefault: false
description: "Live model-serving traffic — must never be preempted by lower-priority work."
```

When the scheduler can't find room for a Pod with a preemption-enabled PriorityClass, it doesn't just leave that Pod `Pending` the way an ordinary Pod would sit (Session 5.4, Part 4). Instead, it looks for a node where evicting one or more **lower-priority** Pods would free enough capacity, and — if it finds one — evicts (preempts) just enough of those lower-priority Pods to make room, then schedules the new, higher-priority Pod in their place. The evicted Pods go back to `Pending` and get rescheduled elsewhere later, exactly like any other unscheduled Pod. This is the concrete mechanism behind "a high-priority training job can bump a lower-priority batch job" — it isn't a metaphor, it's the scheduler's literal, designed behavior once PriorityClasses are in play.

<div class="what-is">
<span class="label">What is... the preemption rule, precisely?</span>
A Pod can only preempt Pods with <strong>strictly lower</strong> priority than its own — never equal, never higher. Two Pods at the same PriorityClass value are never preemption targets for each other, no matter how badly one of them needs the room. This is why priority tiers are usually set deliberately far apart (six figures vs. three figures vs. hundreds, for instance) rather than clustered close together — it removes any realistic chance that two intended tiers accidentally collide at the same value and stop preempting each other the way they were meant to.
</div>

### The real danger: a misconfigured PriorityClass doesn't just misbehave — it can starve everyone

This is the sharpest, most consequential edge in this whole chapter, and it's worth stating plainly: **Kubernetes does not stop a Pod in a low-value team's Namespace from being submitted with a high-value PriorityClass.** Nothing about a Namespace, a ResourceQuota, or even a ResourceQuota's `scopeSelector` restricting which PriorityClasses it *counts* actually prevents a Pod from *using* an unintended PriorityClass in the first place — a `scopeSelector` only changes which quota bucket a Pod's usage gets counted against, it is not an access-control mechanism. A single mislabeled batch job — say, exploratory work in a low-priority team's Namespace that someone (or some copy-pasted manifest) gave the top-tier `inference-critical` PriorityClass — becomes, from the scheduler's point of view, indistinguishable from genuine, business-critical inference traffic. It can never be preempted by real inference-critical work (same priority, never a preemption target), and if there are enough copies of it, it can occupy GPU capacity indefinitely while lower-tier, *legitimately* important work (real research training, say) gets preempted to make room for it instead — the exact inverse of the intended tiering, and a genuinely dangerous, silent failure mode because nothing about it looks broken from the outside: every Pod is Running, every check is green, and the cluster is just quietly starving the wrong team.

The real fix is not a ResourceQuota trick — it's restricting **who is allowed to reference a PriorityClass at all**, using Kubernetes' native RBAC support for a `use` verb on the `priorityclasses` resource in the `scheduling.k8s.io` API group, so only the right service accounts or users in a given Namespace can even submit a Pod naming a given PriorityClass. Getting this wrong is not a hypothetical edge case for a course chapter — it is exactly the kind of misconfiguration this session's project has you find and reason through concretely.

<div class="real-world">
<span class="label">Fair-share scheduling beyond a single PriorityClass check</span>
<ul>
<li>Priority and preemption answer "who wins a single contested moment," but a large multi-team cluster running many concurrent batch and training jobs often needs something more structured: fair-share <strong>queueing</strong>, where jobs wait in a managed queue and are admitted according to each team's configured fair share of the cluster over time, not just a one-shot priority comparison at scheduling time.</li>
<li><a href="https://kueue.sigs.k8s.io/">Kueue</a> is the leading Kubernetes-native project in this space — it layers job queueing, quota-aware admission, and fair-sharing policies across teams on top of the primitives this chapter covers, specifically for batch and ML training workloads where jobs queue for GPU capacity rather than expecting immediate scheduling.</li>
<li>This chapter deliberately does not teach Kueue's mechanics in depth — the goal here is that you recognize fair-share queueing as a real, named layer that exists above ResourceQuota/LimitRange/PriorityClass for exactly the scenarios where those three, on their own, aren't structured enough (e.g., "let every team's queued jobs get a genuinely fair rotating share of the pool over a day," rather than "whoever has the highest PriorityClass wins forever").</li>
</ul>
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>PriorityClass assigns an integer priority to Pods; preemption lets a higher-priority Pod evict strictly-lower-priority Pods to make room for itself when the cluster is full.</li>
<li>A Pod can never preempt another Pod at equal or higher priority — only strictly lower.</li>
<li>Nothing about Namespaces, ResourceQuota, or scopeSelectors stops a Pod from referencing an unintended PriorityClass — that requires RBAC's <code>use</code> verb on the <code>priorityclasses</code> resource, and getting it wrong can silently starve the wrong team while every Pod looks perfectly healthy.</li>
<li>Kueue-style fair-share queueing exists as a further layer above these primitives for large multi-team batch/training scheduling — recognize the name and the problem it solves, without needing its mechanics yet.</li>
</ul>
</div>

---

## Part 5: Worked Example — Two Teams, One 8-GPU Node Pool

Put Parts 1–4 together against a concrete, shared cluster: an 8-GPU node pool split between `research` (fine-tuning/training jobs — can checkpoint and resume, so preemption is an acceptable trade-off) and `inference-serving` (live model-serving traffic — must never be starved).

```yaml
# research: 4-GPU hard cap, 2-GPU-per-pod ceiling, mid-tier priority
apiVersion: v1
kind: ResourceQuota
metadata: { name: research-quota, namespace: research }
spec:
  hard: { requests.nvidia.com/gpu: "4" }
---
apiVersion: v1
kind: LimitRange
metadata: { name: research-limits, namespace: research }
spec:
  limits: [{ type: Container, max: { nvidia.com/gpu: "2" } }]
---
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata: { name: research-training }
value: 500000
preemptionPolicy: PreemptLowerPriority
---
# inference-serving: 4-GPU hard cap, 1-GPU-per-pod ceiling, top-tier priority
apiVersion: v1
kind: ResourceQuota
metadata: { name: inference-serving-quota, namespace: inference-serving }
spec:
  hard: { requests.nvidia.com/gpu: "4" }
---
apiVersion: v1
kind: LimitRange
metadata: { name: inference-serving-limits, namespace: inference-serving }
spec:
  limits: [{ type: Container, max: { nvidia.com/gpu: "1" } }]
---
apiVersion: scheduling.k8s.io/v1
kind: PriorityClass
metadata: { name: inference-critical }
value: 1000000
preemptionPolicy: PreemptLowerPriority
```

Two ResourceQuota hard caps (4 + 4 = 8) exactly cover the 8-GPU pool — a clean, non-overlapping split where each team's ceiling is a real, physical reservation. Walk through what happens as Pods arrive.

**Steady state.** `research` submits three training Pods requesting 2, 1, and 1 GPU (4 total) — all admitted, `research`'s quota is now fully consumed at 4/4. `inference-serving` submits two serving Pods requesting 2 GPUs each (4 total) — all admitted, `inference-serving`'s quota is also fully consumed at 4/4. The 8-GPU pool is now completely claimed, split exactly as designed: 4 to each team.

**Contention.** A new `inference-serving` Pod arrives needing 1 more GPU for a traffic spike. `inference-serving`'s own quota is already at its 4/4 hard cap — this new Pod is **rejected at admission**, before priority or preemption ever enters the picture, because ResourceQuota is checked first and it has no headroom left in its *own* Namespace's budget. Priority and preemption never get a chance to help here, because the constraint that's actually binding is `inference-serving`'s own quota ceiling, not a lack of physical GPUs the scheduler could free up by preempting someone else — this is the sharp edge worth internalizing: **a per-namespace ResourceQuota hard cap is a firm ceiling for that team, regardless of PriorityClass**, and raising it (not preemption) is the real fix if `inference-serving` legitimately needs more than its current 4-GPU share.

**A genuinely useful preemption scenario** looks different: imagine the quota split were softer — say, both namespaces are allowed to request up to 6 GPUs each (an intentionally *overlapping* budget, since 6+6=12 exceeds the physical pool of 8), trusting PriorityClass and preemption, not a hard non-overlapping split, to resolve real contention. Now `inference-serving`'s new 1-GPU Pod is *not* blocked by its own quota (it has headroom up to 6), but the physical pool has zero free GPUs. The scheduler looks for a lower-priority Pod to preempt: `research`'s training Pods (priority 500,000) are all strictly lower than `inference-critical` (priority 1,000,000), so one of them — say, the smallest, a 1-GPU training Pod — is evicted, freeing exactly enough room, and the new inference Pod schedules in its place. The evicted training Pod returns to `Pending` and reschedules once GPU capacity frees up again — an acceptable trade-off, per this scheme's own design, because training jobs checkpoint and resume, while live inference traffic must not be starved.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A non-overlapping quota split (per-team caps summing to exactly the physical pool) makes each team's ceiling a hard, quota-enforced reservation — priority/preemption never even gets consulted, because quota is checked first and is the binding constraint.</li>
<li>An overlapping quota split (per-team caps summing to more than the physical pool) is a deliberate design choice that hands real contention-resolution to PriorityClass and preemption instead of a static reservation — more flexible, but only safe if the priority tiers and the "who's allowed to preempt whom" story are actually reasoned through, which is exactly this session's project.</li>
<li>Whichever design a team picks, it should be a conscious choice, not an accident of whatever quota numbers got typed in first.</li>
</ul>
</div>

---

## Points to Remember

- **A Namespace is a naming and policy-attachment boundary, not an enforcement mechanism** — it enforces zero resource limits on its own; ResourceQuota and LimitRange are what actually turn it into a real multi-tenancy boundary.
- **ResourceQuota caps the cumulative total** a Namespace can consume (cpu, memory, GPU count, storage, object counts), checked at admission time, before the scheduler is ever consulted — and a reasonable, small Pod can be rejected purely because everything admitted ahead of it already consumed the remaining headroom.
- **LimitRange caps what any single Pod can ask for** (`max`), independent of the Namespace's cumulative usage, and is checked *before* ResourceQuota — it also injects sane `default`/`defaultRequest` values into Pods that omit their `resources` block. A real cluster needs both ResourceQuota and LimitRange together; neither alone solves both "how big can one thing be" and "how much can everything add up to."
- **PriorityClass and preemption decide who wins when admitted demand exceeds physical supply** — a Pod can preempt only strictly-lower-priority Pods, never equal or higher, and preempted Pods return to `Pending` to reschedule later, not to failure.
- **Nothing about Namespaces, ResourceQuota, or scopeSelectors stops a Pod from referencing an unintended PriorityClass** — that requires RBAC's `use` verb restriction on the `priorityclasses` resource, and a misconfigured PriorityClass can silently starve the wrong team while every Pod looks perfectly healthy, which is the single most dangerous failure mode this chapter covers.
- **The Core/Pro framing applies here too:** knowing what ResourceQuota and LimitRange do, and reading an admission rejection correctly, is Core-path fluency every developer submitting workloads to a shared cluster needs. Designing a full multi-namespace priority/preemption scheme — reasoning explicitly about starvation risk, quota overlap, and PriorityClass access control — is the Pro-path, architect-owned extension this session's project takes on directly.

---

## Quick Check: Fill in the Blanks

1. A Namespace, by itself, enforces __________ resource limits — it is a naming and policy-attachment boundary, not an enforcement mechanism.
2. A __________ sets a hard, cumulative cap on the total amount of a resource every Pod combined in a Namespace can request.
3. A __________ caps the largest single Pod's request/limit a Namespace will accept, checked independently of the Namespace's running total, and before ResourceQuota.
4. A Pod can only preempt Pods with __________ priority than its own — never equal, never higher.
5. Restricting who may reference a given PriorityClass at all requires RBAC's __________ verb on the `priorityclasses` resource — not a ResourceQuota `scopeSelector`, which only changes which quota bucket usage is counted against.

**Answers:** 1. zero (no) — 2. ResourceQuota — 3. LimitRange — 4. strictly lower — 5. use

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-06/session-6.5-quiz.md`](../../assessments/quizzes/week-06/session-6.5-quiz.md) · Answer key: [`assessments/answer-keys/week-06/session-6.5-quiz-answers.md`](../../assessments/answer-keys/week-06/session-6.5-quiz-answers.md)

Interview-style questions for this topic are in the site's interactive interview-questions page for this session.

## Core path — guided activity

**Quota Gatekeeper.** You'll implement the two admission-time checks a real quota'd Namespace applies to every Pod, in the order a real cluster applies them — LimitRange's per-pod ceiling first, then ResourceQuota's cumulative namespace budget — against a simulated `research` and `inference-serving` Namespace sharing an 8-GPU pool, and see exactly which Pods get admitted, which get rejected, and why. Full instructions: [`codebase/exercises/week-06/session-6.5/`](../../codebase/exercises/week-06/session-6.5/).

## Pro path — extended challenge

Design a full multi-namespace quota + PriorityClass scheme for a 3-team shared 8-GPU cluster (`research`, `inference-serving`, `platform-experiments`), audit a given census of currently-running Pods against that scheme, and write an explicit, evidence-based starvation-prevention argument — including catching a deliberately planted PriorityClass misconfiguration along the way.

## What's next

Session 6.6 — **Week 6 Lab: Mini Build Day** — pulls together everything from this week (networking, storage, autoscaling, model serving, and this session's multi-tenancy controls) into one hands-on build.
