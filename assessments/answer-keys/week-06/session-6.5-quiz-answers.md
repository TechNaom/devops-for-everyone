# Session 6.5 Quiz — Answer Key & Grading Guidance

---

**1. Answer: A**

A Namespace is a naming and policy-attachment boundary, not an enforcement mechanism — it provides zero automatic resource isolation between Namespaces on its own. With no ResourceQuota configured on either Namespace, `research` submitting enough Pods to claim all 8 GPUs is entirely possible; nothing about the Namespace object itself, RBAC, or the scheduler enforces any kind of even split or per-team ceiling. B, C, and D all describe automatic fairness mechanisms that do not exist in Kubernetes by default — a ResourceQuota has to be explicitly created per Namespace to get any such cap at all.

---

**2. Model answer.**

ResourceQuota caps the **cumulative total** a Namespace can consume across every Pod combined (e.g., total GPU requests across all Pods in `research` can never exceed 4) — it answers "how much can everything in this Namespace add up to." LimitRange caps what **any single Pod** can ask for (e.g., no one container may request more than 2 GPUs), checked independently of the Namespace's running total — it answers "how big can one thing be." A cluster with only ResourceQuota is still vulnerable to one enormous Pod legitimately consuming an entire team's quota in one shot, leaving nothing for anyone else on that team. A cluster with only LimitRange is still vulnerable to many small, individually-reasonable Pods collectively exceeding what a team should get, since nothing tracks or caps their cumulative total. Both are needed together because they answer genuinely different, both-necessary questions.

Grading guidance: full credit requires correctly stating both caps (cumulative-total vs. per-Pod) and at least one concrete reason a cluster with only one of the two is still vulnerable.

---

**3. Model answer.**

The first Pod (2 GPUs, within the LimitRange max of 2 on its own) passes LimitRange but is rejected by **ResourceQuota**: the Namespace is already at 3/4 GPUs used, and admitting a 2-GPU Pod would push cumulative usage to 5, past the hard cap of 4 — a cumulative-total violation, even though the Pod's own shape is perfectly reasonable and within the per-pod ceiling. The second Pod (3 GPUs in one container) is rejected by **LimitRange** instead, and for a different reason entirely: it exceeds the Namespace's own per-pod max of 2 GPUs, on its own shape, regardless of how much cumulative quota headroom the Namespace might have left. Critically, **LimitRange is checked first** — a real cluster's LimitRange admission controller runs before ResourceQuota is ever consulted, so this second Pod is rejected at the LimitRange stage and its impact on the Namespace's ResourceQuota is never even evaluated.

Grading guidance: full credit requires (a) correctly attributing the first rejection to ResourceQuota's cumulative-total check (3 + 2 > 4) and the second to LimitRange's per-pod ceiling check (3 > 2), and (b) correctly stating that LimitRange runs first, so a Pod that fails it never has its quota impact evaluated at all. Partial credit if the mechanism attribution is right but the ordering is missed or reversed.

---

**4. Answer:**

**No — neither Pod can preempt the other.** The preemption rule is strict: a Pod can only preempt Pods with **strictly lower** priority than its own — never equal, and never higher. Two Pods sharing the exact same PriorityClass value are never preemption targets for each other, regardless of how urgently either one needs the room; whichever one didn't get scheduled simply stays (or goes) `Pending` until capacity frees up some other way (another Pod completing, more nodes being added). This is exactly why real priority tiers are conventionally spaced far apart (e.g., six figures vs. three figures vs. hundreds) — to make it very unlikely two logically distinct tiers ever accidentally collide at the same numeric value and silently stop preempting each other as intended.

Grading guidance: full credit requires stating "no" and correctly identifying the "strictly lower, never equal or higher" rule by name.

---

**5. Model answer.**

Because a Pod with `inference-critical` priority is, from the scheduler's point of view, completely indistinguishable from genuine, business-critical inference traffic, this mislabeled batch job can never be preempted by real inference-critical Pods (same priority — never a valid preemption target for each other), and if the scheme's other tiers (e.g., `research-training`) are strictly lower, this fake-high-priority experiment could preempt *legitimate*, more important work to make room for itself, or simply occupy GPU capacity indefinitely while genuinely lower-tier but more important work gets starved instead — the exact inverse of the intended tiering, and dangerous specifically because nothing about it looks broken: every Pod shows as Running, every health check is green. Namespaces, ResourceQuota, and even a ResourceQuota `scopeSelector` restricting which PriorityClasses it *counts* do nothing to prevent this submission in the first place — a `scopeSelector` only changes which quota bucket a Pod's usage is counted against, it is not an access-control mechanism. The actual fix is Kubernetes' native RBAC support for a **`use` verb on the `priorityclasses` resource** in the `scheduling.k8s.io` API group, restricting which service accounts/users in a given Namespace are even allowed to reference a given PriorityClass at all.

Grading guidance: full credit requires (a) explaining the concrete danger (immune to preemption by its peers, potentially preempting or outcompeting genuinely more important lower-tier work, with no visible symptom), and (b) correctly naming RBAC's `use` verb on the `priorityclasses` resource as the actual missing control — not a ResourceQuota-based answer, which is a common and understandable but incorrect guess here.

---

**6. Model answer.**

Scheme (a) — caps summing to exactly the physical pool — makes each team's ceiling a hard, quota-enforced reservation: ResourceQuota is checked first and is always the binding constraint, so PriorityClass and preemption never even need to get involved to protect a team's share; simple and predictable, at the cost of being rigid (an idle team's unused GPU headroom can't be borrowed by a busy team, even temporarily). Scheme (b) — caps summing to more than the pool — is more flexible: any one team can burst above what would be its "fair" static share when others aren't using theirs, with PriorityClass/preemption resolving the moments when total demand genuinely exceeds supply. The real risk with (b) if set up carelessly: since quota alone won't reliably block anyone (there's more combined headroom than physical GPUs), the *entire* burden of preventing starvation shifts onto the priority/preemption scheme being correctly designed — and if PriorityClass access isn't RBAC-restricted (question 5's exact scenario), scheme (b) has no fallback quota ceiling to contain the damage of a misconfigured or misused PriorityClass the way scheme (a)'s hard, non-overlapping caps would. In other words, (b) trades a simple, self-enforcing safety net for flexibility that depends entirely on getting priority/preemption and PriorityClass access control right — a much larger, riskier surface to get wrong.

Grading guidance: full credit requires (a) identifying the flexibility-vs-rigidity trade-off correctly, and (b) a concrete condition where (b) is riskier — most credibly, that a misconfigured/misused PriorityClass under scheme (b) has no quota ceiling backstopping it, unlike scheme (a)'s hard per-team caps.
