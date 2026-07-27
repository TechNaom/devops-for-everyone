# Session 6.6: Week 6 Lab — Mini Build Day

**Week:** 6 — Kubernetes at Production Scale
**Format:** Live build session + self-paced extension + quiz
**Reading time:** ~15 minutes (this session is mostly building, not reading)

---

## Why this chapter exists

Five sessions in, Week 6 has taken everything Week 5 built and pushed it toward what a shared, production-scale cluster actually demands: how traffic really moves between Pods once you stop assuming every Pod can reach every other Pod, and what a CNI plugin and a NetworkPolicy actually do about it (Session 6.1); how Kubernetes gives a Pod durable storage without baking multi-gigabyte files into a container image, through PersistentVolumes, PersistentVolumeClaims, and StorageClasses (Session 6.2); how the cluster decides, continuously, whether the number of replicas you have right now is the number you actually need, through the HorizontalPodAutoscaler (Session 6.3); how serving a model is never "just a Deployment" — dynamic batching, dedicated serving platforms, and versioned rollouts with canary traffic all exist because inference workloads break the assumptions a plain web-app Deployment gets to make (Session 6.4); and how a shared GPU cluster stays fair and bounded across multiple tenants at once, through Namespaces, ResourceQuotas, and PriorityClasses (Session 6.5). Today, none of that is new information. Today is about proving to yourself that it connects, by designing and writing one coherent manifest set for a small model-serving platform sharing a single namespace on a shared cluster — the kind of thing a real MLOps or platform team actually reviews and applies, not five disconnected YAML files that each happen to be individually correct.

This is the same instinct Session 5.6 built at the end of Week 5, aimed at a harder, more crowded layer of the stack. There, the discipline was "a label selector has to match character-for-character, and a resource block has to exist on every container, or nothing tells you." Here, every one of those same disciplines is still true, plus a new one Week 6 adds on top: on a *shared* cluster, correctness isn't just about whether your own objects are wired together right — it's about whether your namespace's total resource footprint fits inside the boundary a platform team drew around it, and whether the thing you built to protect one tenant's traffic actually protects anything at all. If you can already explain why a Service with a mismatched selector produces zero errors and zero Endpoints (Session 5.2), you already have most of what you need for today — today adds two new versions of that exact same failure shape, one at the network-policy layer and one at the resource-quota layer, both still completely silent to `kubectl apply`.

---

## Part 1: System Design — What the Finished Build Actually Looks Like

Today's build is a small, real model-serving platform: a stable `model-server-v1` and a canary `model-server-v2`, sharing a single Service, running inside one bounded, prioritized, network-restricted namespace on a cluster that also serves other tenants.

**The shape, end to end:**

- **An `inference-lab` namespace.** Session 6.5's multi-tenancy pattern made literal — every object below carries `namespace: inference-lab`, and it's the ResourceQuota and PriorityClasses that turn this from a naming convention into an actually-bounded, fair slice of a shared cluster.
- **One `ResourceQuota` (`inference-lab-quota`).** A hard ceiling on this tenant's CPU, memory, Pod count, Deployment count, and — critically — `requests.nvidia.com/gpu: "3"`. Every number in this build's Deployments is designed to fit inside that ceiling, not chosen independently of it.
- **Two `PriorityClass` objects.** `inference-high-priority` for the stable v1 serving path, `inference-canary-priority` — deliberately lower — for the v2 canary, so that under GPU contention on a shared cluster, the version actually taking customer traffic preempts before the small-blast-radius experiment does, never the other way around.
- **One `NetworkPolicy` (`model-server-allow-gateway-only`).** By default every Pod in a cluster can reach every other Pod, in every namespace — this policy is what actually restricts that, selecting every Pod labeled `app: model-server` and allowing ingress only from Pods labeled `role: gateway`, on port 8080.
- **One `StorageClass` (`fast-model-storage`) and one `PersistentVolumeClaim` (`model-weights-pvc`).** `ReadOnlyMany`, shared by both model-server versions, so model weights live on one mounted volume instead of being baked into either container image.
- **Two Deployments behind one Service — the canary pattern.** `model-server-v1` (2 replicas, high priority) and `model-server-v2` (1 replica, canary priority), both labeled `app: model-server`, both selected by the same `model-server-svc` Service — because a Service has no concept of "which Deployment," only labels, so one Service in front of two Deployments naturally load-balances across both.
- **One `HorizontalPodAutoscaler` (`model-server-v1-hpa`).** Targeting `model-server-v1` only — never the canary, which stays fixed at 1 replica by design — scaling on a custom `requests_in_flight` metric instead of CPU, because an inference request's cost is dominated by time spent waiting on the accelerator, which frequently doesn't show up as high CPU at all.

<div class="diagram">
System shape

Namespace: inference-lab
│
├── ResourceQuota: inference-lab-quota      (requests.nvidia.com/gpu: "3", among others)
├── PriorityClass: inference-high-priority   (for v1)
├── PriorityClass: inference-canary-priority (for v2, deliberately lower)
├── NetworkPolicy: model-server-allow-gateway-only
│     podSelector: app=model-server   allows ingress from: role=gateway, port 8080
├── StorageClass: fast-model-storage  ──►  PVC: model-weights-pvc (ReadOnlyMany, 50Gi)
│
├── Deployment: model-server-v1 (x2, GPU x1 each = 2 GPUs)  ──┐
│     priorityClassName: inference-high-priority              │
│     mounts model-weights-pvc read-only                      ├──►  Service: model-server-svc (ClusterIP)
│                                                              │        selector: app=model-server
└── Deployment: model-server-v2 (x1, GPU x1 = 1 GPU, canary) ─┘        (matches BOTH v1 and v2 Pods)
      priorityClassName: inference-canary-priority
      mounts model-weights-pvc read-only
      (fixed at 1 replica -- never autoscaled)

HPA: model-server-v1-hpa  ──►  targets model-server-v1 only, on custom metric requests_in_flight
</div>

Notice what this deliberately is, and isn't. It isn't a real inference workload — `model-server`'s image is a stand-in, the same honest-stub spirit as every prior lab day's services. It *is* a real, complete, reviewable set of Kubernetes API objects, every one of which was covered by name in this week's other five sessions, wired together the way a shared-cluster platform team would actually have to reason about them: does the total GPU request across every Deployment in this namespace actually fit the quota, and does the thing meant to restrict network access actually restrict anything real? Those two questions are exactly what Part 3 walks through.

---

## Part 2: The Build, Step by Step

**Step 1 — Decide the namespace and its quota before writing a single Deployment.** `inference-lab` is where everything below lives, but the number that actually matters is `inference-lab-quota`'s `requests.nvidia.com/gpu: "3"` — every Deployment you write after this has to be designed against that ceiling, not the other way around.

```yaml
apiVersion: v1
kind: ResourceQuota
metadata:
  name: inference-lab-quota
  namespace: inference-lab
spec:
  hard:
    requests.cpu: "6"
    requests.memory: 12Gi
    limits.cpu: "10"
    limits.memory: 20Gi
    requests.nvidia.com/gpu: "3"
    pods: "10"
    count/deployments.apps: "5"
```

**Step 2 — Write both PriorityClasses before either Deployment references them.** They're cluster-scoped — no `namespace:` field at all — but the Deployments below reference them by name via `spec.template.spec.priorityClassName`, so they need to exist first, conceptually, the same way Session 5.6's ConfigMap needed to exist before the Deployments that read it.

**Step 3 — Write the NetworkPolicy, and get the selector right the first time.** `podSelector: {app: model-server}` has to match the `app` label actually stamped onto both model-server Deployments' Pod templates — not a name that merely looks close. This is Session 5.2's Service-selector lesson, one layer down: a NetworkPolicy whose selector doesn't match any real Pod is created successfully and protects nothing, with no error anywhere.

**Step 4 — Write the StorageClass and PVC, with the access mode named honestly.** `ReadOnlyMany` lets every model-server Pod — both versions — mount the same model weights concurrently. `WaitForFirstConsumer` on the StorageClass delays actually provisioning storage until a GPU-scheduled Pod lands somewhere, so the volume ends up in the same zone the Pod does, instead of guessing up front.

**Step 5 — Write `model-server-v1`, the stable path, with its GPU math done deliberately.** 2 replicas × `nvidia.com/gpu: "1"` each = 2 GPUs, on purpose — leaving exactly 1 GPU of the namespace's 3-GPU quota for the canary in Step 6. `priorityClassName: inference-high-priority`, and the same non-negotiable `resources` block (both `requests` and `limits`, `cpu`/`memory` **and** `nvidia.com/gpu`, the extended resource requiring equal values in both places) Week 5 already established.

```yaml
      priorityClassName: inference-high-priority
      containers:
        - name: model-server
          resources:
            requests:
              cpu: "500m"
              memory: "1Gi"
              nvidia.com/gpu: "1"
            limits:
              cpu: "1"
              memory: "2Gi"
              nvidia.com/gpu: "1"
```

**Step 6 — Write `model-server-v2`, the canary, fixed deliberately at 1 replica.** 1 replica × `nvidia.com/gpu: "1"` = the 3rd and final GPU the quota allows — v1's 2 plus v2's 1 equals exactly 3, not 4. `priorityClassName: inference-canary-priority`, the deliberately lower class, so a canary experiment is the first thing that waits or gets evicted under GPU contention, never the stable path.

**Step 7 — Write one Service in front of both Deployments, and say out loud what it can't do.** `model-server-svc`'s selector is `{app: model-server}`, matching Pods from *both* Deployments on purpose. `kube-proxy` then load-balances across every matching Endpoint roughly equally, so with 2 v1 replicas and 1 v2 replica, traffic lands roughly 2:1 — an artifact of replica *count*, not a configured percentage. A plain Kubernetes Service cannot express "route exactly 5% of traffic to v2"; that needs a service mesh's traffic-split object or an ingress controller's canary annotations. This build approximates a canary split via replica ratio and documents that as an approximation, not a substitute.

**Step 8 — Write the HPA, targeting only the stable path, on a metric that actually reflects inference load.** `model-server-v1-hpa` targets `model-server-v1` by name — never the canary — scaling on a custom `requests_in_flight` metric rather than CPU, because a GPU-bound inference workload can be maxed out on concurrent requests while its CPU graph looks nearly idle.

**Step 9 — Validate the whole manifest set before trusting it.** With no live cluster required, a validation script can catch every silent, no-error mistake this specific build invites: do Deployment selectors match their own Pod templates, does the canary Service's selector actually cover both versions, does every container carry `resources.requests`/`resources.limits`, do GPU requests equal GPU limits, does the *total* requested GPU across every Deployment actually fit the namespace's ResourceQuota, does every `priorityClassName` reference a PriorityClass that exists, does the PVC's `storageClassName` reference a StorageClass that exists, does the NetworkPolicy's selector match a real workload, and does the HPA target an existing Deployment with sane `minReplicas`/`maxReplicas`. That script — `validate_manifests.py` — is part of this session's exercise: it can catch exactly these mechanical, cross-object mistakes; it cannot replace `kubectl apply --dry-run=server` against a real API server, and it cannot tell you whether the cluster it's eventually applied to actually has a NetworkPolicy-enforcing CNI, an RWX-capable storage backend, a GPU device plugin, or a custom-metrics adapter installed.

---

## Part 3: "Done Well" vs. "Done Technically"

It's entirely possible to write every object this build needs — the right kinds, the right names, nothing missing — and still ship something that silently fails to protect anything, or silently gets rejected by the very quota meant to keep this namespace fair, with `kubectl apply` reporting success for every single object it does manage to create.

**Done technically (passes, but misses the point):** Every object exists, spelled correctly enough to look right at a skim. `model-server-allow-gateway-only`'s `podSelector` reads `app: model-serverr` — one extra letter, introduced by a typo nobody caught in review. The NetworkPolicy is created successfully, matches zero real Pods, and enforces nothing — every Pod that was supposed to be locked down to gateway traffic only is left exactly as open as it would be with no NetworkPolicy at all, and nothing anywhere in `kubectl apply`'s output says so. Separately, `model-server-v2` ships with `replicas: 2` instead of `1` — a change someone made to "give the canary a bit more headroom" without re-checking the quota math. Now this namespace's total requested `nvidia.com/gpu` is 4 (2 from v1, 2 from v2), one over the ResourceQuota's hard ceiling of 3. Every individual Deployment file is still perfectly valid YAML. `kubectl apply -f .` applies both without complaint, one at a time — right up until whichever Deployment happens to be created *last* gets rejected at admission time with a quota-exceeded error, a failure that depends entirely on apply order, not on which file is "wrong."

**Done well (the actual goal):** The NetworkPolicy's `podSelector` is checked against the actual `app` label on both Deployments' Pod templates, not assumed correct because the file "looks right" — the same mechanical comparison Session 5.2 first demanded of a Service selector, applied one layer down. Every Deployment's GPU request is summed *across the whole namespace*, not read one file at a time, and checked against the ResourceQuota's hard ceiling before anything is applied — 2 GPUs from v1 plus 1 GPU from v2 equals exactly 3, matching the quota precisely, with zero headroom left to spare for a mistake. And the whole manifest set gets run through something like `validate_manifests.py` before anyone calls it done, specifically because this script's two hardest-to-eyeball checks — a NetworkPolicy selector against real Pod labels, and a *sum* of GPU requests across every Deployment in the namespace against a single quota number — are exactly the two categories of mistake a human reviewer, looking at files one at a time, is most likely to miss.

The gap between these two versions isn't more objects — the same eleven Kubernetes objects exist either way, in files that are individually valid YAML and would each pass `kubectl apply` without a single error in isolation. It's whether the *relationships between* those objects — a selector matching real Pod labels, a sum of resource requests fitting inside a shared ceiling, a priority class actually existing, a storage class actually existing — were verified mechanically, or assumed correct because nothing crashed on the first pass. That's the same lesson Session 5.6 taught at the end of Week 5, now one layer deeper into what a *shared*, production-scale cluster actually demands: the parts existing is not the bar. The parts being correctly wired together, and something actually checking that they are — across the whole namespace, not just within one file — is.

---

## Part 4: Reflection — What Clicked, What's Still Fuzzy

Before Week 6's written exam, take five honest minutes to answer these for yourself:

- Could you explain, without looking back at any chapter, why a NetworkPolicy with a typo'd `podSelector` produces zero errors anywhere — not "it's like the Service selector bug," but the actual mechanical reason a CNI's dataplane never gets told anything is wrong? If that's fuzzy, Session 6.1 is worth a second pass.
- When you summed `model-server-v1` and `model-server-v2`'s GPU requests against `inference-lab-quota`, did it feel obvious that this was a *namespace-wide* check, not a per-Deployment one — or did it take a second look to notice the bug wasn't inside either Deployment file at all?
- If someone handed you this exact manifest set right now and asked "will this actually enforce the network restriction it claims to, and will it actually fit the cluster's quota," could you answer both from reading the YAML alone — or would you need `kubectl describe networkpolicy` and `kubectl describe resourcequota` against a real cluster to know for sure?

This isn't busywork. Week 7 builds directly on top of the assumption that you can already read a whole manifest set — not just one file — and reason about the relationships that span every object in it, because Infrastructure as Code raises the same stakes again: a Terraform module that looks correct in isolation can still silently conflict with another module's state, the same shape of bug this session just spent an entire build day teaching you to hunt for by hand.

---

## Points to Remember

- **A NetworkPolicy's `podSelector` that matches zero real Pods is created successfully and enforces nothing** — the same silent-failure shape as a mismatched Service selector, one layer down at the network layer, and it depends on the cluster's CNI actually enforcing NetworkPolicy at all.
- **On a shared cluster, correctness includes whether your namespace's *total* resource footprint fits inside its ResourceQuota** — not just whether each Deployment is individually valid. A GPU-quota overrun only shows up as an admission-time rejection of whichever Deployment happens to be applied last, a failure mode that depends on apply order, not on which file is "wrong."
- **PriorityClasses give a shared, contended cluster a deliberate answer to "who gets preempted first"** — the stable, traffic-serving path should sit higher than a canary or experiment, so scarce GPU capacity is reclaimed from the small-blast-radius workload first, never the other way around.
- **A single Service in front of two Deployments approximates a canary split via replica ratio, not a configurable percentage** — a real, weighted traffic split needs a service mesh or an ingress controller's canary feature; a plain Kubernetes Service has no notion of "5% of traffic" at all.
- **This build reuses every earlier session's rules as one connected system, not five separate facts.** The CNI/NetworkPolicy model explains what actually restricts Pod-to-Pod traffic; PV/PVC/StorageClass explain how model weights get mounted without living in an image; the HPA explains how replica count responds to real load; the canary pattern explains how two versions share one Service; and ResourceQuota/PriorityClass explain how all of it stays fair and bounded on a cluster this namespace doesn't have entirely to itself.

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-06/session-6.6-quiz.md`](../../assessments/quizzes/week-06/session-6.6-quiz.md) · Answer key: [`assessments/answer-keys/week-06/session-6.6-quiz-answers.md`](../../assessments/answer-keys/week-06/session-6.6-quiz-answers.md)

Interview-style questions for this topic:

1. *"Design, at a high level, a manifest set for a model-serving platform on a shared GPU cluster, with a stable version and a canary. What objects do you need, and what's the one relationship between two of them that's most likely to silently break?"*
2. *"A NetworkPolicy exists, `kubectl apply` reported no errors, and yet traffic that should be blocked is getting through. Walk me through your diagnostic process."*
3. *"Two Deployments in the same namespace each look individually correct, but applying both together gets one of them rejected by the API server. What's going on, and how would you have caught it before ever running `kubectl apply`?"*
4. *"Why can't a plain Kubernetes Service express 'send 5% of traffic to the canary,' and what would you actually reach for if a team needed that?"*
5. *"A teammate says a Kubernetes manifest set for a shared cluster is 'done' because every object applies without an error. What would you check before agreeing, specifically for a multi-tenant, GPU-scheduled workload?"*

The full Week 6 written exam, covering all six sessions, is in [`assessments/written-exams/week-06-exam.md`](../../assessments/written-exams/week-06-exam.md).

---

## Core path — guided activity

Build the full manifest set described in Part 1 — the namespace and its quota, both PriorityClasses, the NetworkPolicy, the StorageClass and PVC, the v1/v2 Deployment pair behind one Service, and the HPA — then find and fix the two intentional bugs shipped in this session's exercise (a NetworkPolicy selector typo and a GPU-quota overrun), and confirm the included `validate_manifests.py` script passes every check once both are fixed. Full starter structure: [`codebase/exercises/week-06/session-6.6/`](../../codebase/exercises/week-06/session-6.6/).

## Pro path — extended challenge

Extend `validate_manifests.py` with one additional, genuinely useful check of your own design — for instance, flagging a NetworkPolicy with no matching Deployment in the manifest set at all (as distinct from a selector that merely typos an otherwise-real label), or flagging a canary Deployment that shares a PriorityClass with its stable counterpart instead of sitting strictly lower. Then write a short paragraph, from a platform-team lead's seat, on which of this script's checks you'd actually want wired into a real CI pipeline as a merge-blocking gate before any of these manifests reach a shared cluster, versus which stay advisory-only — the same required-vs-informational line Sessions 1.6, 3.6, 4.6, and 5.6 have each raised, now applied to a multi-tenant, GPU-scheduled manifest set.

## What's next

**Week 6's written exam** covers all six sessions — cluster networking and the CNI, storage in Kubernetes, autoscaling, model serving patterns, multi-tenancy on shared GPU clusters, and this session's synthesis build. Week 7 picks up with Infrastructure as Code — Terraform fundamentals, modules, state management at scale, and provisioning GPU clusters — building directly on the assumption that you can already reason about a whole set of infrastructure objects as one connected system, not five files that each happen to look correct on their own.
