# Policy Solution & Reasoning: Drift-Detection & Alerting for a Shared GPU Cluster

## Part 1 — Classifying this scenario's 7 findings

| Finding | Tier | Why |
|---|---|---|
| `bucket-shared-scratch` added, untagged, `public_read: true` | **PAGE** | A brand-new, completely untracked, publicly-readable bucket with no owner is an active exposure of unknown contents, discovered by nobody until this job ran. There's no "wait and see" here — treat it exactly like the equivalent finding in the Core exercise's own worked scenario. |
| `sg-nlp-serving` gains port 22 open | **PAGE** | An open SSH port on a tenant-facing security group in a shared cluster is a live, currently-exploitable network exposure the moment it lands, not something that should sit until a weekly review. |
| `bucket-nlp-checkpoints` loses `cost-center` tag (no security change) | **REVIEW** | Nothing is exposed and nothing behaves differently — this is a billing/attribution problem, not a security incident. It should be fixed, but nobody needs to be woken up for it. |
| `gpu-pool-nlp-h100` flips `spot` from false to true | **PAGE** (or immediate REVIEW at minimum) | This silently changes the reliability guarantee of production GPU capacity a team may be relying on for a long training run — the cloud provider can reclaim spot capacity with little warning. If this wasn't a deliberate, communicated cost-saving decision, it's a real operational risk hiding behind a field that looks like a minor config detail. |
| `gpu-quota-us-east-h100` `requested_count` doubles (8 -> 16) | **REVIEW**, escalate to **PAGE** if unexplained | A doubled quota request is either a legitimate, already-approved change that the declared file hasn't caught up with yet, or an unreviewed request racking up cost/approval risk. The report alone can't distinguish these — see Part 2, category 3 for the general rule. |
| `alarm-shared-gpu-utilization` `threshold` drops 90 -> 75 | **REVIEW** | The change makes the alarm *more* sensitive, not less — it's very unlikely to be a security or cost regression. Still worth a human confirming it was an intentional tuning decision, not a fat-fingered typo, before the next incident makes the difference visible. |
| `bucket-vision-checkpoints` `description` wording changes only | **INFORM** | Zero effect on security, cost, or behavior. Log it so the drift history stays complete, but nobody needs to act on it. |

## Part 2 — General rules

1. **Public exposure / broad network access changes -> always PAGE.**
   This category should almost never be downgraded because the cost of a
   false alarm (a few minutes of an engineer's attention confirming a
   change was intentional and already reviewed) is trivially smaller than
   the cost of a missed one (proprietary model weights or training data
   exposed for however long it takes someone to notice on their own). A
   policy that lets *any* instance of this category default to REVIEW is
   betting that nothing bad happens in the gap between now and the next
   scheduled review — a bet a shared, multi-tenant GPU cluster shouldn't
   take.
2. **A missing required tag with nothing else changed -> REVIEW, batched.**
   This is different in kind from category 1 because nothing is currently
   *exposed* — the resource behaves identically and is reachable by
   exactly the same things it was before. The harm here is purely
   administrative (an unattributable line item on next month's bill), and
   it compounds slowly rather than being exploitable the instant it
   happens. Batching a handful of these into one weekly review ticket is
   both safe and far less noisy than paging on each one individually.
3. **GPU quota / capacity-type field changes -> REVIEW by default, PAGE if
   unexplained or undocumented.** This is genuinely the hardest category
   because the drift report has no way to know *why* the number changed —
   a `requested_count` doubling could be a routine, already-approved
   capacity increase for a scheduled training run, or an unreviewed
   request nobody signed off on. The missing information is: is there a
   corresponding approval ticket, PR, or change record for this specific
   change? In its absence, the safe default is to treat the finding as
   REVIEW-but-urgent (same-day, not "whenever the weekly review happens")
   rather than either extreme — PAGE-every-time would burn out an on-call
   rotation on legitimate scheduled changes, and defaulting silently to
   COSMETIC (as the Core exercise's classifier currently does) risks
   missing a real, costly, unreviewed quota grab.
4. **Pure metadata/cosmetic changes -> INFORM, never silently drop.** Even
   a policy this permissive should still log every finding, because a
   drift-detection system that silently discards "cosmetic" findings
   loses its own audit trail — and a field that looks purely cosmetic
   today (a description string) could be the first hint of a pattern
   (someone editing resources by hand more often than expected) that only
   becomes visible by reviewing the accumulated log later.

## Part 3 — The classifier's blind spots

1. It is **not** safe to leave GPU quota and `spot`/capacity changes
   permanently un-classified in a real monthly job for this cluster.
   Defaulting them to `COSMETIC` means the report's own summary line
   ("Dangerous: 3, Cosmetic: 4") actively undersells the risk in this
   scenario — a reader skimming only the counts would reasonably assume
   the quota doubling and the spot flip are as harmless as a description
   wording change, when in fact both carry real operational and cost
   risk this chapter's Part 4 discusses directly (GPU quota is slow and
   expensive to acquire; unreviewed quota changes are exactly the kind of
   drift that costs money silently).
2. A **direction-sensitive, threshold-aware rule** is the right shape for
   both categories, not a flat "any change is dangerous" rule (too noisy
   — every legitimate autoscale event would page someone) and not a flat
   "ignore" rule (misses real risk). Concretely: for quota/count fields,
   flag any *increase* above some percentage (e.g., more than 25% higher
   than declared) as needing same-day review, since increases are what
   drive unbudgeted cost, while decreases are lower urgency (a team
   losing capacity they thought they had shows up as a scheduling failure
   they'll notice and report themselves). For `spot`, flag any
   `false -> true` transition specifically (the direction that introduces
   new reclaim risk) while treating `true -> false` as informational
   only (someone made a workload *more* reliable, not less). This mirrors
   the reasoning already used for the alarm `threshold` finding in Part
   1: the *direction* of a change, not just the fact that a field
   changed, is what determines whether it's worth anyone's attention.
